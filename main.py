import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = 'python'
import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime, date
import plotly.graph_objects as go
import locale

# --- Setup Locale & Imports ---

# Set locale for currency formatting
try:
    locale.setlocale(locale.LC_ALL, 'id_ID.UTF-8')
except locale.Error:
    try:
        locale.setlocale(locale.LC_ALL, 'id_ID')
    except locale.Error:
        try:
            locale.setlocale(locale.LC_ALL, 'Indonesian_Indonesia.1252')
        except locale.Error:
            print("Warning: Could not set Indonesian locale for currency. Using fallback.")


# Import modules from your project (Assuming these perform Text Mining only, not deep learning/LLMs)
from QnA import questions
from evaluation import scorer
from QnA import text_mining

# Directories
REPORTS_DIR = Path.cwd() / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


# --- Helper Functions ---

def format_rupiah(amount):
    """Formats a number into Indonesian Rupiah format."""
    try:
        return locale.currency(float(amount), grouping=True, symbol='Rp ', international=False).split('.')[0] 
    except Exception:
        return f"Rp {int(amount):,.0f}".replace(",", "_").replace(".", ",").replace("_", ".")

def format_rupiah_juta(amount):
    """Formats a number into 'Rp X.X Juta' format."""
    amount_in_millions = float(amount) / 1_000_000
    try:
        formatted = locale.format_string("%.1f", amount_in_millions, grouping=True)
        return f"Rp {formatted} Juta"
    except Exception:
        return f"Rp {amount_in_millions:,.1f} Juta".replace(",", "_").replace(".", ",").replace("_", ".")

def calculate_level(months):
    """Determines the experience level based on months of experience."""
    return questions.determine_level(months)

def save_csv(user_id, df):
    path = REPORTS_DIR / f"{user_id}.csv"
    df.to_csv(path, index=True)

def load_csv(user_id):
    path = REPORTS_DIR / f"{user_id}.csv"
    if path.exists():
        return pd.read_csv(path, index_col=0)
    return None

def compute_final(user_id, metadata, df):
    """
    Computes the final interview verdict and score.
    """
    if len(df.columns) < 2 or df.loc["Answer"].iloc[1:].dropna().empty:
          return {
             "final_score": 0.0,
             "final_status": "INTERVIEW BELUM LENGKAP",
             "wage_evaluation": {"status": False, "reason": "Data wawancara teknis tidak ada."} 
         }
        
    last_q_col = df.columns[-1]
    grades_series = df.loc["Grade", df.columns[1:-1]]
    valid_grades = grades_series.apply(pd.to_numeric, errors='coerce').dropna().tolist()
    
    try:
        wage_demand = float(df.loc["Answer", last_q_col]) if pd.notna(df.loc["Answer", last_q_col]) else 0.0
    except (ValueError, IndexError, TypeError):
        wage_demand = 0.0
        
    job_positions = questions.get_job_positions()
    pos = metadata.get("position")
    company_wage = job_positions.get(pos, {}).get('standard', 0)

    avg_score = sum(valid_grades) / len(valid_grades) if valid_grades else 0.0
    
    wage_eval = scorer.evaluate_wage(wage_demand, company_wage)
    
    if 'reason' not in wage_eval:
        wage_eval['reason'] = ""
    
    if not wage_eval["status"]:
        final_status = "TOLAK - Permintaan Gaji Terlalu Tinggi"
        final_score = avg_score
    elif avg_score >= 0.8:
        final_status = "TERIMA"
        final_score = avg_score
    else:
        final_status = "TOLAK - Skor Wawancara Rendah"
        final_score = avg_score

    verdict = {
        "final_score": final_score,
        "final_status": final_status,
        "wage_evaluation": wage_eval,
        "company_wage": company_wage
    }
    return verdict
    
def top_keywords_from_answers(df):
    """Extracts top keywords from all interview answers (excluding Gaji question)."""
    # Mengambil semua jawaban dari Q1 sampai pertanyaan sebelum Gaji
    answers = df.loc["Answer"].iloc[1:-1].astype(str).tolist() 
    
    valid_answers = [a for a in answers if a.strip() and a.lower() not in ('nan', '0.0')]

    if not valid_answers:
        return [("Tidak Ada Jawaban Teknis", 0)]

    keywords = text_mining.extract_top_keywords(valid_answers, top_n=3)
    return keywords

# --- Streamlit App Setup & Styling ---

st.set_page_config(
    page_title="Sistem Wawancara Hire-ON", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

# Custom Styling (menggunakan styling sebelumnya)
st.markdown("""
<style>
/* Primary Green Color Palette */
:root {
    --primary-green: #28a745; 
    --light-green: #e6f7ed;  
    --text-color: #333333;
    --background-color: white;
}

body {
    color: var(--text-color);
    background-color: var(--background-color);
}

/* Header & Title */
h1, h2, h3, h4, h5, h6 {
    color: var(--primary-green);
}

.stTitle {
    color: var(--primary-green);
    font-weight: 700;
}

/* Sidebar */
.css-1lcbmhc, .css-1d391kg { /* Target for sidebar and main content */
    background-color: var(--light-green); 
}

/* Buttons */
.stButton>button {
    background-color: var(--primary-green);
    color: white;
    border: none;
    border-radius: 5px;
    padding: 10px 20px;
}
.stButton>button:hover {
    background-color: #1e7e34; 
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
    border-bottom: 2px solid var(--primary-green);
}
.stTabs [data-baseweb="tab"] {
    background-color: var(--light-green);
    color: var(--text-color);
    border-radius: 5px 5px 0 0;
    border-bottom: none;
    font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background-color: var(--primary-green);
    color: white;
    border-bottom: 2px solid var(--primary-green);
}

/* Metrics */
[data-testid="stMetric"] label {
    color: var(--text-color);
}
[data-testid="stMetric"] div[data-testid="stMarkdownContainer"] {
    color: var(--primary-green) !important;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


st.title("Sistem Wawancara **Hire-ON**")
st.markdown("Aplikasi berbasis **Text Mining** untuk penyaringan kandidat dan penilaian wawancara.")

# Sidebar menu
st.sidebar.header("Navigasi")
menu_options = ["Wawancara", "Dasbor Hasil"]
selected_menu = st.sidebar.radio("Pilih Halaman", menu_options, index=0)

# --- Interview Section ---
if selected_menu == "Wawancara":
    
    st.markdown("---")
    tab1, tab2 = st.tabs(["**1. Data Diri Awal**", "**2. Pertanyaan Wawancara**"])

    # 1. Data Diri Awal
    with tab1:
        st.header("Data Diri (Pre-Interview)")
        st.markdown("Mohon lengkapi data berikut sebelum memulai sesi pertanyaan.")
        
        if 'metadata' not in st.session_state:
            st.session_state.metadata = {}

        name = st.text_input("Nama Lengkap", key="interview_name")
        birthdate = st.date_input("Tanggal Lahir", value=date(2000, 1, 1), max_value=date.today(), key="interview_bdate")
        
        position_options = questions.get_job_positions()
        position_keys = list(position_options.keys())
        
        def format_position_juta(pos):
            standard_wage = position_options[pos]['standard']
            return f"{pos} (Gaji Standar: {format_rupiah_juta(standard_wage)})"

        position = st.selectbox(
            "Posisi yang Diinginkan",
            position_keys,
            format_func=format_position_juta,
            key="interview_position"
        )
        
        months_experience = st.number_input(
            "Total Bulan Pengalaman Kerja (Relevan)", 
            min_value=0, 
            max_value=120, 
            value=0, 
            key="interview_months"
        )
        
        if st.button("Mulai Sesi Pertanyaan", use_container_width=True, key="start_interview_button"):
            if not name:
                st.error("Masukkan Nama Lengkap Anda.")
            elif (date.today() - birthdate).days / 365 < 18:
                st.error("Usia minimal adalah 18 tahun.")
            else:
                user_id = name.replace(" ", "_").lower()
                
                difficulty_level = calculate_level(months_experience)
                
                # Questions list: Q1, Q2, Q3 onwards, Last (Wage)
                questions_list_full = ["Ceritakan tentang diri Anda."] + \
                                    [f"Pengalaman kerja (dalam bulan) untuk posisi {position}."] + \
                                    questions.get_questions_for_position(position, difficulty_level) + \
                                    ["Ekspektasi Gaji (dalam Rupiah)"]

                cols = ["Label"] + [f"Q{i+1}" for i in range(len(questions_list_full))]
                df = pd.DataFrame(index=["Question", "Answer", "Grade"], columns=cols)
                
                df.loc["Question", df.columns[1:]] = questions_list_full
                
                # Hapus pengisian otomatis Q1 dan Q2 agar wajib dijawab di Tab 2
                df.loc["Grade", "Q1"] = 0.0 
                df.loc["Grade", "Q2"] = 0.0 
                
                st.session_state.user_id = user_id
                st.session_state.metadata = {
                    "name": name,
                    "birthdate": str(birthdate),
                    "position": position,
                    "months_experience": months_experience,
                    "difficulty_level": difficulty_level,
                    "wage_expectation": None
                }
                
                save_csv(user_id, df)
                st.success(f"Data tersimpan. Level Kesulitan: **{difficulty_level}**. Lanjut ke tab **Pertanyaan Wawancara**.")
                st.rerun()

    # 2. Pertanyaan Wawancara
    with tab2:
        if "user_id" in st.session_state and 'metadata' in st.session_state:
            user_id = st.session_state.user_id
            metadata = st.session_state.metadata
            df = load_csv(user_id)
            
            if df is None:
                st.error("Kesalahan: Data wawancara tidak dapat dimuat. Silakan kembali ke tab **Data Diri Awal**.")
            else:
                st.header(f"Sesi Wawancara untuk **{metadata['name']}**")
                st.info(f"Posisi: **{metadata['position']}** | Level: **{metadata['difficulty_level']}** | Pengalaman: **{metadata['months_experience']} Bulan**")
                
                answers_row = df.loc["Answer"] 
                
                # Perbaikan Logika Next: Mencari pertanyaan yang kolom "Answer" nya kosong (NaN, "", atau "0.0")
                q_cols = df.columns[1:]
                
                next_q_label = None
                next_q_idx = None
                
                for i, col in enumerate(q_cols):
                    answer_val = answers_row.get(col)
                    # Cek jika NaN, string kosong, atau string "0.0" (jika input angka gaji belum diisi)
                    if pd.isna(answer_val) or str(answer_val).strip() in ("", "0.0"): 
                        next_q_label = col
                        next_q_idx = i + 1 
                        break
                
                if next_q_label is None:
                    st.success("Semua pertanyaan telah dijawab. Silakan menuju ke **Dasbor Hasil**.")
                else:
                    question_label_col = next_q_label
                    question_text = df.loc["Question", question_label_col]
                    
                    st.subheader(f"Pertanyaan ke-{next_q_idx} / {len(df.columns)-1}")
                    
                    if "Ekspektasi Gaji" in question_text:
                        st.warning("Ini adalah pertanyaan terakhir. **Jawab dalam satuan Juta Rupiah (Contoh: 8.0 untuk Rp 8.000.000).**")
                        
                        answer_in_millions = st.number_input(
                            f"**{question_text}** (Juta Rp)", 
                            min_value=0.0, 
                            value=0.0, 
                            step=0.5, 
                            format="%.1f",
                            key=f"q_answer_{next_q_idx}"
                        )
                        answer_str = str(answer_in_millions * 1_000_000)
                    else:
                        st.markdown(f"**{question_text}**")
                        answer_str = st.text_area("Tulis Jawaban Anda di Sini", height=150, key=f"q_answer_{next_q_idx}")
                    
                    if st.button(f"Kirim Jawaban Q{next_q_idx}", use_container_width=True, key=f"submit_q{next_q_idx}"):
                        is_salary_q = "Ekspektasi Gaji" in question_text
                        
                        if not answer_str or (is_salary_q and float(answer_str) <= 0.0) or (not is_salary_q and answer_str.strip() == ""):
                            st.error("Mohon berikan jawaban yang valid.")
                            st.stop()
                        
                        df.loc["Answer", question_label_col] = answer_str 

                        final_grade = 0.0
                        if not is_salary_q:
                            try:
                                # Proses Penilaian
                                rel_score = text_mining.get_relevance_score(answer_str, question_text)
                                sent_score = text_mining.get_sentiment_score(answer_str)
                                final_grade = (rel_score + (sent_score + 1)/2)/2
                                final_grade = round(final_grade, 4)
                            except Exception as e:
                                st.error(f"Error saat penilaian: {e}")
                                final_grade = 0.0
                            
                            df.loc["Grade", question_label_col] = final_grade
                        
                        save_csv(user_id, df)
                        
                        if is_salary_q:
                            st.session_state.metadata["wage_expectation"] = float(answer_str)
                            st.success("Jawaban Gaji tersimpan. Wawancara selesai!")
                        else:
                            st.success(f"Jawaban tersimpan. Nilai: **{final_grade}**.")
                            
                        st.rerun()
        else:
            st.info("Silakan isi formulir di tab **Data Diri Awal** terlebih dahulu untuk memulai.")
            
# ----------------------------------------------------------------------
## Dasbor Hasil (Dashboard) 
# ----------------------------------------------------------------------

elif selected_menu == "Dasbor Hasil":
    
    st.header("Dasbor Hasil Wawancara")
    st.markdown("Masukkan nama Anda untuk memuat laporan hasil wawancara.")
    
    dash_name_input = st.text_input("Nama Lengkap Anda", key="dash_user_name_result")
    
    if dash_name_input:
        user_id = dash_name_input.replace(" ", "_").lower()
        df = load_csv(user_id)
        
        has_answers = False
        # Cek apakah ada jawaban (minimal Q1 dijawab)
        if df is not None and df.loc["Answer"].iloc[1:].astype(str).str.strip().ne("").any():
             has_answers = True


        if not has_answers:
            st.error(f"Data wawancara untuk **{dash_name_input}** belum ditemukan atau belum lengkap.")
        else:
            # --- Reconstruct metadata ---
            months_exp = 0
            wage_exp = 0.0
            position = 'Posisi Tidak Diketahui'

            try:
                # Q2 seharusnya sudah diisi jika pengguna berhasil menyelesaikan Q2 di tab 2
                months_exp_str = df.loc["Answer", "Q2"] if "Q2" in df.columns and pd.notna(df.loc["Answer", "Q2"]) else "0"
                months_exp = int(float(months_exp_str))
            except:
                months_exp = 0

            try:
                wage_exp = float(df.loc["Answer"].iloc[-1]) if len(df.columns) > 1 and pd.notna(df.loc["Answer"].iloc[-1]) else 0.0
            except:
                wage_exp = 0.0

            if 'metadata' in st.session_state and st.session_state.metadata.get("name") == dash_name_input:
                position = st.session_state.metadata["position"]
            else:
                try:
                    q_start_col = "Q3" 
                    if q_start_col in df.columns:
                        q3_text = df.loc["Question", q_start_col]
                        job_positions = questions.get_job_positions()
                        position = next((p for p, data in job_positions.items() 
                                          if p.lower() in q3_text.lower() or p.split()[0].lower() in q3_text.lower()), 
                                          'Data Scientist')
                except Exception:
                    position = 'Data Scientist'

            st.session_state.metadata = {
                "name": dash_name_input, 
                "position": position, 
                "months_experience": months_exp, 
                "wage_expectation": wage_exp, 
                "difficulty_level": calculate_level(months_exp)
            }

            verdict = compute_final(user_id, st.session_state.metadata, df)
            
            st.markdown("---")
            st.subheader(f"Ringkasan Hasil untuk **{dash_name_input}**")

            ## 📊 Ringkasan Metrik
            col_sc, col_st, col_lvl = st.columns(3)
            
            with col_sc:
                st.metric(label="Rata-rata Nilai Wawancara", value=f"{verdict['final_score']:.2f}")

            with col_st:
                # Determine status color based on final_status
                status_color = "#28a745" if "TERIMA" in verdict["final_status"] else "#dc3545"
                st.markdown(f"""
                    <div style='text-align: center;'>
                        <p style='color:var(--text-color); margin-bottom: 0.5rem; font-weight: 500;'>Status Akhir</p>
                        <p style='color:{status_color}; font-size:24px; font-weight:bold; margin-top: 0;'>{verdict['final_status']}</p>
                    </div>
                """, unsafe_allow_html=True)

            with col_lvl:
                st.metric(label="Level Kesulitan Pertanyaan", value=st.session_state.metadata["difficulty_level"])

            st.markdown("---")

            ## 💰 Evaluasi Ekspektasi Gaji
            st.subheader("Evaluasi Ekspektasi Gaji")
            wage_eval = verdict["wage_evaluation"]
            company_wage = verdict.get("company_wage", questions.get_job_positions().get(position, {}).get('standard', 0))

            col_wage_demand, col_wage_standard, col_wage_status = st.columns(3)
            with col_wage_demand:
                st.metric("Ekspektasi Gaji Kandidat", format_rupiah_juta(wage_exp))
            with col_wage_standard:
                st.metric("Gaji Standar Perusahaan", format_rupiah_juta(company_wage))
            with col_wage_status:
                # Check if overall rejection is due to low score
                if "TERIMA" not in verdict["final_status"] and verdict['final_score'] < 0.8:
                    wage_status_text = "DITOLAK (Skor Rendah)"
                    wage_status_color = "#dc3545"
                else:
                    wage_status_text = "DITERIMA" if wage_eval['status'] else "DITOLAK"
                    wage_status_color = "#28a745" if wage_eval['status'] else "#dc3545"
                
                st.markdown(f"""
                    <div style='text-align: center;'>
                        <p style='color:var(--text-color); margin-bottom: 0.5rem; font-weight: 500;'>Status Ekspektasi Gaji</p>
                        <p style='color:{wage_status_color}; font-size:20px; font-weight:bold; margin-top: 0;'>{wage_status_text}</p>
                    </div>
                """, unsafe_allow_html=True)

            # Show rejection reasons
            if not wage_eval['status']:
                reason = wage_eval.get('reason', 'Alasan penolakan tidak tersedia.') 
                st.error(f"**Alasan Penolakan Gaji:** {reason}")

            # Show overall rejection reason if due to low score
            if "TERIMA" not in verdict["final_status"] and verdict['final_score'] < 0.8:
                st.error(f"**Alasan Penolakan Keseluruhan:** Rata-rata skor wawancara ({verdict['final_score']:.2f}) kurang dari 0.8")

            st.markdown("---")
            
            ## 📉 Analisis Per Pertanyaan
            st.subheader("Analisis Per Pertanyaan")
            
            all_grades = df.loc["Grade", df.columns[1:-1]]
            valid_scores_series = pd.to_numeric(all_grades, errors='coerce').dropna()
            valid_scores = valid_scores_series.tolist()
            valid_q_labels = valid_scores_series.index.tolist()
            
            if valid_scores:
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=valid_q_labels,
                    y=valid_scores,
                    name='Nilai Pertanyaan',
                    marker_color=['#28a745' if score >= 0.8 else '#ffc107' if score >= 0.5 else '#dc3545' for score in valid_scores]
                ))
                fig.add_hline(
                    y=0.8,
                    line_dash="dash",
                    line_color="#dc3545",
                    annotation_text="Ambang Batas Kelulusan (0.8)",
                    annotation_position="top right"
                )
                fig.update_layout(
                    title="Perbandingan Nilai Jawaban dengan Ambang Batas",
                    xaxis_title="Nomor Pertanyaan",
                    yaxis_title="Nilai (0.0 - 1.0)",
                    showlegend=False
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Belum ada jawaban pertanyaan teknis yang dinilai.")


            ## 📝 Topik Utama Jawaban
            st.subheader("Topik Utama Jawaban (Keywords)")
            top_keys = top_keywords_from_answers(df)
            
            keywords_html = "<ul>"
            for k, v in top_keys:
                 keywords_html += f"<li>**{k.title()}** (Relevansi: {v:.2f})</li>"
            keywords_html += "</ul>"
            st.markdown(keywords_html, unsafe_allow_html=True)
            
            st.markdown("---")

            ## 🎉 Pesan Akhir & Unduh Laporan
            st.subheader("Pesan Akhir")
            if "TERIMA" in verdict["final_status"]:
                st.success(f"**Selamat {dash_name_input}!** Anda **DITERIMA** di posisi **{st.session_state.metadata['position']}**.")
            else:
                st.error(f"**Mohon Maaf {dash_name_input}**, Anda **DITOLAK**. Pertimbangkan untuk meningkatkan kualitas jawaban (skor rata-rata: {verdict['final_score']:.2f}) dan/atau menyesuaikan ekspektasi gaji.")

            st.markdown("---")
            st.subheader("Unduh Laporan")
            csv_bytes = df.to_csv(index=True).encode('utf-8')
            st.download_button(
                "Unduh Laporan Wawancara (CSV)", 
                csv_bytes, 
                file_name=f"laporan_wawancara_{user_id}_{date.today()}.csv",
                mime="text/csv"
            )