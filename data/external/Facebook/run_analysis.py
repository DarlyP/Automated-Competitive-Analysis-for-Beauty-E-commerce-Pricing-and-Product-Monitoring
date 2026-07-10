import pandas as pd
import logging
from pathlib import Path
from src.extraction.price_extractor import extract_prices
from src.extraction.product_extractor import extract_product_info

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

def run_analysis():
    base_dir = Path(__file__).parent
    input_file = base_dir / "output" / "combined_ads_batch2.csv"
    output_file = base_dir / "output" / "cleaned_ads_analysis_batch2.csv"

    if not input_file.exists():
        logger.error(f"File not found: {input_file}")
        return

    logger.info(f"Membaca data dari {input_file.name}...")
    df = pd.read_csv(input_file)
    logger.info(f"Total baris awal: {len(df)}")

    # Tempat menyimpan kolom ekstraksi
    price_original_list = []
    price_promo_list = []
    discount_list = []
    currency_list = []
    promo_type_list = []
    promo_keywords_list = []
    
    product_name_list = []
    brand_list = []
    category_list = []

    logger.info("Mengekstrak Harga, Promo, dan Produk dari teks iklan (Mohon tunggu)...")
    for idx, row in df.iterrows():
        text = str(row.get("ad_body_text", ""))
        title = str(row.get("ad_title", ""))
        
        full_text = f"{title}\n{text}"

        # Extract Prices
        price_info = extract_prices(full_text)
        price_original_list.append(price_info.get("price_original"))
        price_promo_list.append(price_info.get("price_promo"))
        discount_list.append(price_info.get("discount_percentage"))
        currency_list.append(price_info.get("price_currency"))
        promo_type_list.append(price_info.get("promo_type"))
        promo_keywords_list.append(price_info.get("promo_keywords"))

        # Extract Products
        prod_info = extract_product_info(full_text)
        product_name_list.append(prod_info.get("product_name"))
        brand_list.append(prod_info.get("brand"))
        category_list.append(prod_info.get("product_category"))

    # Menambahkan kolom baru ke DataFrame
    df["price_original"] = price_original_list
    df["price_promo"] = price_promo_list
    df["discount_percentage"] = discount_list
    df["price_currency"] = currency_list
    df["promo_type"] = promo_type_list
    df["promo_keywords"] = promo_keywords_list
    
    df["product_name"] = product_name_list
    df["brand"] = brand_list
    df["product_category"] = category_list

    # Menyimpan DataFrame yang sudah dibersihkan
    df.to_csv(output_file, index=False, encoding="utf-8-sig")
    
    logger.info(f"\n=======================================================")
    logger.info(f"✅ Analisis & Pembersihan Selesai!")
    logger.info(f"   Total baris diproses: {len(df)}")
    logger.info(f"   Harga & Promo ditemukan pada: {df['price_original'].notna().sum() + df['price_promo'].notna().sum()} iklan")
    logger.info(f"   Produk spesifik terdeteksi pada: {df['product_name'].notna().sum()} iklan")
    logger.info(f"   Disimpan di: output/{output_file.name}")
    logger.info(f"=======================================================")

if __name__ == "__main__":
    run_analysis()
