import pandas as pd
import glob
import os

def merge_and_clean():
    output_dir = r"C:\Users\user\Documents\Coding\Portofolio\Automated-Competitive-Analysis-for-Beauty-E-commerce-Pricing-and-Product-Monitoring\Analysis_Data\Data\New folder\output"
    all_files = glob.glob(os.path.join(output_dir, "*.csv"))
    
    df_list = []
    print("Membaca file-file CSV...")
    for f in all_files:
        if "final_merged_cleaned_ads.csv" in f: 
            continue
        try:
            df = pd.read_csv(f, low_memory=False)
            df_list.append(df)
            print(f" - {os.path.basename(f)}: {len(df)} baris data.")
        except Exception as e:
            print(f"Gagal membaca {os.path.basename(f)}: {e}")
    
    if not df_list:
        print("Tidak ada file CSV yang ditemukan.")
        return
        
    # Menggabungkan semua data
    merged_df = pd.concat(df_list, ignore_index=True)
    initial_rows = len(merged_df)
    print(f"\nTotal data setelah digabungkan (masih kotor): {initial_rows} baris.")
    
    # Cleaning 1: Hapus baris yang kosong semua
    merged_df.dropna(how='all', inplace=True)
    
    # Cleaning 2: Hapus data yang sama persis di seluruh kolom
    merged_df.drop_duplicates(inplace=True)
    
    # Cleaning 3: Hapus data dengan ad_id (ID iklan) yang sama
    if 'ad_id' in merged_df.columns:
        # Hapus data yang tidak punya ID (karena tidak valid)
        merged_df.dropna(subset=['ad_id'], inplace=True)
        # Hapus duplikat ID iklan, pertahankan yang pertama kali muncul
        merged_df.drop_duplicates(subset=['ad_id'], keep='first', inplace=True)
        
    final_rows = len(merged_df)
    print(f"Total data setelah dibersihkan dan duplikat dihapus: {final_rows} baris.")
    print(f"Jumlah data duplikat/kotor yang berhasil dibuang: {initial_rows - final_rows} baris.")
    
    # Simpan ke file final
    output_file = os.path.join(output_dir, "final_merged_cleaned_ads.csv")
    merged_df.to_csv(output_file, index=False)
    print(f"\nSukses! Data gabungan yang bersih disimpan di:\n{output_file}")

if __name__ == '__main__':
    merge_and_clean()
