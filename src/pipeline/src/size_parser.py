import re

def parse_size_and_pack(text: str) -> dict:
    result = {
        "size_value": None,
        "size_unit": None,
        "pack_count": 1,
        "total_content_value": None,
        "total_content_unit": None,
        
        # New required fields
        "net_content_value": None,
        "net_content_unit": None,
        "content_per_unit_value": None,
        "content_per_unit_unit": None,
        "package_count": 1,
        "package_unit": None,
        "dose_strength_value": None,
        "dose_strength_unit": None,
        "equivalent_pair_count": None,
        
        "size_text_raw": None,
        "size_parse_status": "FAILED",
        "size_parse_confidence": "NONE",
        "size_parse_rule": "NONE"
    }
    
    if not text or not isinstance(text, str):
        result["size_parse_status"] = "EMPTY"
        return result
        
    # Replace decimal comma with period before parsing (e.g. 9,5ML -> 9.5ML)
    text_processed = re.sub(r'(\d),(\d)', r'\1.\2', text)
    text_lower = text_processed.lower()
    result["size_text_raw"] = text_lower
    
    # Exclude vitamin names like B6, B12 from being parsed as sizes
    text_lower = re.sub(r'\bb\d+\b', '', text_lower)
    
    units = r'(?:ml|l|g|gr|kg|mg|oz|fl oz|pcs|pc|sheets|sheet|tablets|tablet|capsules|capsule|softgels|softgel|caplets|caplet|sachets|sachet|pairs|patches|patch|\'s)'
    
    # Map units to standard
    unit_map = {
        "l": "ml", "liter": "ml", "liters": "ml", 
        "kg": "g", "kilo": "g", "kilogram": "g", "gr": "g",
        "pcs": "pcs", "pc": "pcs", "piece": "pcs", "pieces": "pcs", "'s": "pcs",
        "tablet": "tablets", "capsule": "capsules", "sachet": "sachets",
        "sheet": "sheets", "patch": "patches", "softgel": "softgels", "caplet": "caplets"
    }

    def normalize_unit(u, v):
        u = u.strip()
        u = unit_map.get(u, u)
        if u == 'ml' and 'l' in u and u != 'ml': # Handle L to ml if it was originally L
            pass # Handled below by looking at raw
        return u, v
        
    def apply_multiplier(u, v, orig_u):
        if orig_u in ["l", "liter", "liters"]:
            return "ml", v * 1000
        if orig_u in ["kg", "kilo", "kilogram"]:
            return "g", v * 1000
        return u, v

    # Case 1: Equivalent pairs e.g. 14'S / 7 Pairs or 60's / 30 pairs
    pair_match = re.search(r'(\d+)\s*(?:\'s|pcs|patches)\s*/\s*(\d+)\s*pairs?', text_lower)
    if pair_match:
        result["package_count"] = int(pair_match.group(1))
        result["package_unit"] = "patches" if "patch" in text_lower else "pcs"
        result["equivalent_pair_count"] = int(pair_match.group(2))
        
        result["pack_count"] = result["package_count"]
        result["size_value"] = result["equivalent_pair_count"]
        result["size_unit"] = "pairs"
        
        result["size_parse_status"] = "SUCCESS"
        result["size_parse_confidence"] = "HIGH"
        result["size_parse_rule"] = "EQUIVALENT_PAIRS"
        return result

    # Case 2: Multi-component explicit e.g. 6 sachet x 15ml or 10x9.5ml
    multi_match = re.search(r'(\d+)\s*(' + units + r')?\s*[x\*]\s*(\d+(?:\.\d+)?)\s*(' + units + r')', text_lower)
    if multi_match:
        pkg_cnt = int(multi_match.group(1))
        pkg_unit = multi_match.group(2)
        content_val = float(multi_match.group(3))
        content_unit_orig = multi_match.group(4)
        
        content_unit, content_val = apply_multiplier(*normalize_unit(content_unit_orig, content_val), content_unit_orig)
        
        result["package_count"] = pkg_cnt
        result["package_unit"] = normalize_unit(pkg_unit, 1)[0] if pkg_unit else "pcs"
        result["content_per_unit_value"] = content_val
        result["content_per_unit_unit"] = content_unit
        
        result["net_content_value"] = pkg_cnt * content_val
        result["net_content_unit"] = content_unit
        
        result["pack_count"] = pkg_cnt
        result["size_value"] = content_val
        result["size_unit"] = content_unit
        result["total_content_value"] = result["net_content_value"]
        result["total_content_unit"] = content_unit
        
        result["size_parse_status"] = "SUCCESS"
        result["size_parse_confidence"] = "HIGH"
        result["size_parse_rule"] = "MULTI_COMPONENT_MULTIPLY"
        return result
        
    # Case 2b: Multi-component explicit reversed e.g. 15ml x 6 sachet
    multi_match_rev = re.search(r'(\d+(?:\.\d+)?)\s*(' + units + r')\s*[x\*]\s*(\d+)\s*(' + units + r')?', text_lower)
    if multi_match_rev:
        content_val = float(multi_match_rev.group(1))
        content_unit_orig = multi_match_rev.group(2)
        pkg_cnt = int(multi_match_rev.group(3))
        pkg_unit = multi_match_rev.group(4)
        
        content_unit, content_val = apply_multiplier(*normalize_unit(content_unit_orig, content_val), content_unit_orig)
        
        result["package_count"] = pkg_cnt
        result["package_unit"] = normalize_unit(pkg_unit, 1)[0] if pkg_unit else "pcs"
        result["content_per_unit_value"] = content_val
        result["content_per_unit_unit"] = content_unit
        
        result["net_content_value"] = pkg_cnt * content_val
        result["net_content_unit"] = content_unit
        
        result["pack_count"] = pkg_cnt
        result["size_value"] = content_val
        result["size_unit"] = content_unit
        result["total_content_value"] = result["net_content_value"]
        result["total_content_unit"] = content_unit
        
        result["size_parse_status"] = "SUCCESS"
        result["size_parse_confidence"] = "HIGH"
        result["size_parse_rule"] = "MULTI_COMPONENT_MULTIPLY_REV"
        return result

    # Case 3: Dose strength + package count e.g. Krill Oil 1000mg 50'S or 500Mg - 30 Softgels
    dose_match = re.search(r'(\d+(?:\.\d+)?)\s*(mg|mcg|iu)(?:.*?)\b(\d+)\s*(?:\'s|capsules|capsule|tablets|tablet|softgels|softgel|caplets|caplet|pcs)\b', text_lower)
    if dose_match:
        dose_val = float(dose_match.group(1))
        dose_unit = dose_match.group(2)
        pkg_cnt = int(dose_match.group(3))
        
        result["dose_strength_value"] = dose_val
        result["dose_strength_unit"] = dose_unit
        result["package_count"] = pkg_cnt
        if "softgel" in text_lower:
            result["package_unit"] = "softgels"
        elif "caplet" in text_lower:
            result["package_unit"] = "caplets"
        elif "capsule" in text_lower:
            result["package_unit"] = "capsules"
        elif "tablet" in text_lower:
            result["package_unit"] = "tablets"
        else:
            result["package_unit"] = "pcs"
        
        result["pack_count"] = pkg_cnt
        # DO NOT treat dose_strength as size_value/net_content
        result["size_value"] = None
        result["size_unit"] = None
        
        result["size_parse_status"] = "SUCCESS"
        result["size_parse_confidence"] = "HIGH"
        result["size_parse_rule"] = "DOSE_AND_COUNT"
        return result

    # Find all sizes
    candidates = list(re.finditer(r'(\d+(?:\.\d+)?)\s*(' + units + r')\b', text_lower))
    if candidates:
        pcs_candidates = [c for c in candidates if normalize_unit(c.group(2).strip(), 1)[0] == 'pcs']
        content_candidates = [c for c in candidates if normalize_unit(c.group(2).strip(), 1)[0] not in ['pcs', 'tablets', 'capsules', 'softgels', 'caplets', 'sachets', 'pairs', 'sheets', 'patches']]
        count_candidates = [c for c in candidates if normalize_unit(c.group(2).strip(), 1)[0] in ['pcs', 'tablets', 'capsules', 'softgels', 'caplets', 'sachets', 'pairs', 'sheets', 'patches']]
        
        if count_candidates and content_candidates:
            # 1pc + 20g or 18'S ... 130ML
            pkg_cnt = int(float(count_candidates[0].group(1)))
            pkg_unit = normalize_unit(count_candidates[0].group(2).strip(), 1)[0]
            
            content_val = float(content_candidates[0].group(1))
            content_unit_orig = content_candidates[0].group(2).strip()
            content_unit, content_val = apply_multiplier(*normalize_unit(content_unit_orig, content_val), content_unit_orig)
            
            result["package_count"] = pkg_cnt
            result["package_unit"] = pkg_unit
            
            # Defect 8: Only populate per-unit content when explicit multiplication exists.
            result["content_per_unit_value"] = None
            result["content_per_unit_unit"] = None
            
            # Defect 8 & 9: Do not implicitly multiply
            result["net_content_value"] = content_val
            result["net_content_unit"] = content_unit
            
            result["pack_count"] = pkg_cnt
            result["size_value"] = content_val
            result["size_unit"] = content_unit
            result["total_content_value"] = content_val
            result["total_content_unit"] = content_unit
            
            result["size_parse_status"] = "SUCCESS"
            result["size_parse_confidence"] = "HIGH"
            result["size_parse_rule"] = "IMPLICIT_MULTI_COMPONENT"
            return result
        elif len(content_candidates) > 1:
            # 100g + 20g
            unit1_orig = content_candidates[0].group(2).strip()
            unit2_orig = content_candidates[1].group(2).strip()
            unit1, val1 = apply_multiplier(*normalize_unit(unit1_orig, float(content_candidates[0].group(1))), unit1_orig)
            unit2, val2 = apply_multiplier(*normalize_unit(unit2_orig, float(content_candidates[1].group(1))), unit2_orig)
            
            if unit1 == unit2:
                result["size_value"] = val1
                result["size_unit"] = unit1
                result["net_content_value"] = val1 + val2
                result["net_content_unit"] = unit1
                result["total_content_value"] = result["net_content_value"]
                result["total_content_unit"] = unit1
                result["size_parse_status"] = "SUCCESS"
                result["size_parse_confidence"] = "HIGH"
                result["size_parse_rule"] = "ADDITIVE_COMPONENT"
            else:
                result["size_value"] = val1
                result["size_unit"] = unit1
                result["net_content_value"] = val1
                result["net_content_unit"] = unit1
                result["size_parse_status"] = "SUCCESS"
                result["size_parse_confidence"] = "HIGH"
                result["size_parse_rule"] = "FIRST_STANDARD_SIZE"
            return result
        else:
            c = candidates[-1]
            unit_orig = c.group(2).strip()
            unit, val = apply_multiplier(*normalize_unit(unit_orig, float(c.group(1))), unit_orig)
            
            if unit in ['pcs', 'tablets', 'capsules', 'softgels', 'caplets', 'sachets', 'pairs', 'sheets', 'patches']:
                result["package_count"] = int(val)
                result["package_unit"] = unit
                result["pack_count"] = int(val)
            else:
                result["size_value"] = val
                result["size_unit"] = unit
                result["net_content_value"] = val
                result["net_content_unit"] = unit
                result["total_content_value"] = val
                result["total_content_unit"] = unit
                
            result["size_parse_status"] = "SUCCESS"
            result["size_parse_confidence"] = "HIGH"
            result["size_parse_rule"] = "STANDARD_SIZE_REGEX"
            
    return result
