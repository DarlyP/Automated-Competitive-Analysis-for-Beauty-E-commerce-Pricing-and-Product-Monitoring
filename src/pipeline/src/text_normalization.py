import re
import polars as pl

def load_brand_aliases(path):
    try:
        df = pl.read_csv(path)
        if len(df) == 0:
            return {}
        aliases = df.to_dicts()
        return {x['original_brand'].strip().lower(): x['normalized_brand'] for x in aliases}
    except Exception:
        return {}

def normalize_brand(brand: str, aliases: dict) -> str:
    if not brand or not isinstance(brand, str):
        return brand
    brand_lower = brand.strip().lower()
    return aliases.get(brand_lower, brand.strip().title())

def generate_brand_proposals(df: pl.DataFrame, run_id: str = None):
    """Generate brand alias proposals based on raw brands."""
    from src.config import config
    if "brand_raw" not in df.columns:
        return
        
    import string
    
    brand_stats = df.filter(pl.col("brand_raw").is_not_null()).group_by("brand_raw").agg([
        pl.len().alias("count"),
        pl.col("platform").unique().alias("platforms")
    ]).to_dicts()
    
    proposals = []
    
    def simplify(b):
        # Remove whitespace and punctuation for basic clustering
        s = re.sub(r'\s+', '', b)
        s = s.translate(str.maketrans('', '', string.punctuation))
        return s.lower()
        
    def levenshtein(s1, s2):
        if len(s1) < len(s2):
            return levenshtein(s2, s1)
        if len(s2) == 0:
            return len(s1)
        prev = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            curr = [i + 1]
            for j, c2 in enumerate(s2):
                ins = prev[j + 1] + 1
                dlt = curr[j] + 1
                sub = prev[j] + (c1 != c2)
                curr.append(min(ins, dlt, sub))
            prev = curr
        return prev[-1]

    existing_aliases = load_brand_aliases(config.brand_aliases_path)
    approved_targets = set(existing_aliases.values())

    def get_sort_key(row, simp_str):
        raw = row["brand_raw"]
        norm = raw.strip().title()
        lower_raw = raw.strip().lower()
        
        # 1. approved alias dictionary
        in_approved = 1 if (lower_raw in existing_aliases or norm in approved_targets) else 0
        
        # 2. highest affected-record count
        count = row["count"]
        
        # 3. highest source-platform coverage
        platforms_count = len(row["platforms"])
        
        # 4. smallest normalized edit distance
        dist = levenshtein(simp_str, lower_raw)
        
        # 5. lexical ascending normalized candidate
        lexical = norm
        
        return (-in_approved, -count, -platforms_count, dist, lexical)

        
    clusters = {}
    for row in brand_stats:
        b = row["brand_raw"]
        simp = simplify(b)
        if simp not in clusters:
            clusters[simp] = []
        clusters[simp].append(row)
        
    for simp, rows in clusters.items():
        if len(rows) > 1:
            # Sort by multi-factor tie-breaking hierarchy
            rows.sort(key=lambda x: get_sort_key(x, simp))
            canonical = rows[0]["brand_raw"].strip().title()
            
            for row in rows:
                if row["brand_raw"] != canonical:
                    proposals.append({
                        "original_brand": row["brand_raw"],
                        "proposed_normalized_brand": canonical,
                        "affected_record_count": row["count"],
                        "source_platforms": "|".join(sorted(row["platforms"])),
                        "evidence": "Deterministic similarity (case/punctuation/whitespace)",
                        "confidence_score": 0.95,
                        "status": "AUTO_APPROVED_EXACT",
                        "review_notes": ""
                    })
                
    schema = {
        "original_brand": pl.Utf8, "proposed_normalized_brand": pl.Utf8, 
        "affected_record_count": pl.Int64, "source_platforms": pl.Utf8, 
        "evidence": pl.Utf8, "confidence_score": pl.Float64, 
        "status": pl.Utf8, "review_notes": pl.Utf8
    }
    
    if run_id:
        out_dir = config.runs_dir / run_id
        out_dir.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = config.output_dir
        
    if proposals:
        df_prop = pl.DataFrame(proposals, schema=schema)
        # Sort explicitly
        df_prop = df_prop.sort(["original_brand", "proposed_normalized_brand", "source_platforms", "status", "affected_record_count"])
        # We only output proposed aliases (which currently is everything we found here since we only match deterministically)
        df_prop.write_csv(out_dir / "proposed_brand_aliases.csv")
        df_prop.write_csv(out_dir / "brand_alias_review.csv")
    else:
        empty_df = pl.DataFrame(schema=schema)
        empty_df.write_csv(out_dir / "proposed_brand_aliases.csv")
        empty_df.write_csv(out_dir / "brand_alias_review.csv")

def clean_product_name(name: str) -> str:
    if not name or not isinstance(name, str):
        return name
    # Remove promo tags like [Clearance Sale], Promo, Sale, Special Price
    tags_to_remove = [
        r"\[clearance sale\]", r"clearance sale", r"promo", r"special price", r"sale"
    ]
    name_lower = name.lower()
    for tag in tags_to_remove:
        name_lower = re.sub(tag, "", name_lower, flags=re.IGNORECASE)
    
    # Clean up multiple spaces and punctuation
    name_clean = re.sub(r'\s+', ' ', name_lower).strip()
    return name_clean.title()

def extract_core_name(name: str, brand: str) -> str:
    if not name or not isinstance(name, str):
        return name
    name_clean = clean_product_name(name)
    
    # Remove brand from the beginning of the name if it exists
    if brand and isinstance(brand, str):
        brand_pattern = re.escape(brand)
        name_clean = re.sub(f"^{brand_pattern}", "", name_clean, flags=re.IGNORECASE).strip()
        name_clean = name_clean.lstrip(" -")
        
    return name_clean

def normalize_variant_name(name: str) -> str:
    # Just basic cleanup for variants
    if not name or not isinstance(name, str):
        return name
    return re.sub(r'\s+', ' ', name).strip().title()
