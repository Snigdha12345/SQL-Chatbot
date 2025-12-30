import streamlit as st
import pandas as pd
from utils.llm_utils import ask_gemini

st.set_page_config(page_title="AI Data Analysis", layout="wide")
st.title("AI Data Cleaning & Insight Assistant")

uploaded_file = st.file_uploader("Upload your CSV or Excel file", type=["csv", "xlsx"])

if uploaded_file:

    # ---------- LOAD DATA ----------
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        all_sheets = pd.read_excel(uploaded_file, sheet_name=None)
        sheet_names = list(all_sheets.keys())
        selected_sheet = st.selectbox("Select a sheet to analyze", sheet_names)
        df = all_sheets[selected_sheet]

    st.subheader("Raw Data Preview")
    st.dataframe(df, height=300)

    # ---------- DATA CLEANING ----------
    df_clean = df.copy()

    original_shape = df_clean.shape
    missing_before = df_clean.isna().sum().sum()

    df_clean.columns = [col.strip().replace(" ", "_").lower() for col in df_clean.columns]
    df_clean.drop_duplicates(inplace=True)
    df_clean.fillna(method="ffill", inplace=True)
    df_clean.fillna(method="bfill", inplace=True)

    missing_after = df_clean.isna().sum().sum()
    new_shape = df_clean.shape

    st.subheader("Cleaned Data")
    st.dataframe(df_clean, height=300)

    st.info(
        f"""
**Data Cleaning Summary**
• Rows before: {original_shape[0]}, rows after: {new_shape[0]}  
• Removed duplicates: {original_shape[0] - new_shape[0]}  
• Missing values before: {missing_before}, after: {missing_after}  
• Column names standardized (snake_case)
"""
    )

    # ---------- SUMMARY STATISTICS ----------
    st.subheader("Summary Statistics")
    summary_df = df_clean.describe(include="all")
    st.dataframe(summary_df, height=350)

    # ---------- AI INSIGHT GENERATOR ----------
    st.subheader("AI Insight Generator")

    if st.button("Generate Insights"):
        with st.spinner("Analyzing your data..."):

            sample_rows = df_clean.head(10).to_markdown()
            summary_stats = summary_df.to_markdown()

            prompt = f"""
You are a professional data analyst writing insights for a business audience.

STRICT OUTPUT RULES:
- Do NOT include questions, prompts, or instruction-like headings.
- Do NOT guess or invent issues.
- Use ONLY the data provided.
- If something cannot be concluded, state that clearly.
- Write in natural paragraphs with clear bullet points where helpful.

Dataset columns:
{list(df_clean.columns)}

Sample rows:
{sample_rows}

Summary statistics:
{summary_stats}

Data cleaning results:
- Missing values after cleaning: {missing_after}
- Duplicate rows removed: {original_shape[0] - new_shape[0]}

Write a clear explanation that covers:

• What this dataset represents and its structure  
• The most important relationships and correlations, explained simply  
• Why these relationships might exist based on the data  
• The condition of the data after cleaning (and whether any issues remain)  
• The practical business meaning of these findings  

Write confidently and clearly for a non-technical reader.
"""

            insights = ask_gemini(prompt)

        st.markdown("### AI Insights")
        st.markdown(insights)

    # ---------- SQL + EXPLANATION ----------
    st.subheader("SQL + Explanation")

    user_q = st.text_input("Ask a data or cleaning-related question")

    if st.button("Generate SQL"):
        if user_q.strip():
            with st.spinner("Generating SQL..."):

                prompt = f"""
You are an SQL expert helping a business user.

Table name: data  
Columns: {list(df_clean.columns)}

User question:
\"\"\"{user_q}\"\"\"  

SQL RULES:
- Keep SQL simple and readable
- Prefer clear thresholds (example: payment_delay > 25)
- Avoid advanced statistics unless explicitly requested
- Return only ONE query

Format:

SQL:
<only SQL code>

Explanation:
<plain English explanation>
"""

                answer = ask_gemini(prompt)

            if "SQL:" in answer:
                parts = answer.split("SQL:", 1)[1].split("Explanation:", 1)
                st.code(parts[0].strip(), language="sql")
                if len(parts) > 1:
                    st.markdown("#### Explanation")
                    st.markdown(parts[1].strip())
            else:
                st.markdown(answer)

    # ---------- FULL REPORT ----------
st.subheader("Generate Full Report")

if st.button("Generate Report"):
    with st.spinner("Generating report..."):

        # ✅ DEFINE sample_rows HERE
        sample_rows = df_clean.head(10).to_markdown()
        summary_stats = df_clean.describe(include="all").to_markdown()

        report_prompt = f"""
You are a data consultant creating a report for a non-technical client.

Write a clear narrative report. Do NOT list questions or headings as questions.
Just explain naturally in paragraphs and bullet points.

Cover these points in order:
- What this dataset represents
- Key patterns and trends
- Important relationships (explain simply)
- Data quality after cleaning
- Business implications

Dataset sample:
{sample_rows}

Summary statistics:
{summary_stats}
"""

        report_text = ask_gemini(report_prompt)

    st.markdown("### Full Report")
    st.markdown(report_text)

    st.download_button(
        label="⬇️ Download Report",
        data=report_text,
        file_name="ai_data_report.txt",
        mime="text/plain",
    )
