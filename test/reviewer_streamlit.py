"""
Yuvas Code Reviewer - Streamlit App
=====================================
Streamlit UI for ETL code review utility
"""

import streamlit as st
import pandas as pd
import json
import os
from pathlib import Path
from datetime import datetime
import sys

# Import your reviewer module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from reviewer import review_files, load_rules

# Page configuration
st.set_page_config(
    page_title="Yuvas Code Reviewer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        border-radius: 5px;
        padding: 0.5rem;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #145a8a;
    }
    .success-box {
        padding: 1rem;
        border-radius: 5px;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        border-radius: 5px;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 5px;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'review_results' not in st.session_state:
    st.session_state.review_results = None
if 'output_file' not in st.session_state:
    st.session_state.output_file = None

# Main header
st.markdown('<div class="main-header">🔍 Yuvas Code Reviewer</div>', unsafe_allow_html=True)
st.markdown("---")

# Create two columns for layout
left_col, right_col = st.columns([1, 2])

# ============================================================================
# LEFT COLUMN - INPUT SECTION
# ============================================================================
with left_col:
    st.header("📂 Input Configuration")
    
    # Input mode selection
    input_mode = st.radio(
        "Select Input Mode:",
        ["Upload Files", "Select from Folder"],
        key="input_mode"
    )
    
    uploaded_files = []
    folder_files = []
    
    # File upload mode
    if input_mode == "Upload Files":
        st.markdown("#### Upload Files")
        uploaded_files = st.file_uploader(
            "Choose .py or .ipynb files",
            type=['py', 'ipynb'],
            accept_multiple_files=True,
            help="You can select multiple files"
        )
        
        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} file(s) uploaded")
            with st.expander("View uploaded files"):
                for f in uploaded_files:
                    st.text(f"• {f.name}")
    
    # Folder selection mode
    else:
        st.markdown("#### Select Folder")
        folder_path = st.text_input(
            "Enter folder path:",
            placeholder="C:\\path\\to\\your\\code\\folder",
            help="Enter the full path to the folder containing your code files"
        )
        
        if folder_path and os.path.exists(folder_path):
            # Find all .py and .ipynb files
            folder_files = list(Path(folder_path).glob("**/*.py")) + \
                          list(Path(folder_path).glob("**/*.ipynb"))
            
            if folder_files:
                st.success(f"✅ Found {len(folder_files)} file(s)")
                with st.expander("View files in folder"):
                    for f in folder_files:
                        st.text(f"• {f.name}")
            else:
                st.warning("⚠️ No .py or .ipynb files found in folder")
        elif folder_path:
            st.error("❌ Folder not found")
    
    st.markdown("---")
    
    # Configuration section
    st.markdown("#### ⚙️ Configuration")
    
    # Rules file path
    default_rules = "C:\\Learning\\GEN_AI_LEARNING\\MY_AI_EAGLE\\Eagle_Workspace\\Python_Core\\Yuvas_Code_Reviewer\\rules\\pyspark_rules.json"
    rules_path = st.text_input(
        "Rules JSON Path:",
        value=default_rules,
        help="Path to your rules configuration file"
    )
    
    # Check if rules file exists
    if os.path.exists(rules_path):
        st.success("✅ Rules file found")
        try:
            rules = load_rules(rules_path)
            st.info(f"📋 Loaded {len(rules.get('rules', []))} rules")
        except Exception as e:
            st.error(f"❌ Error loading rules: {e}")
    else:
        st.error("❌ Rules file not found")
    
    st.markdown("---")
    
    # Review button
    st.markdown("#### 🚀 Start Review")
    review_button = st.button("🔍 Review Code", type="primary", use_container_width=True)
    
    if review_button:
        # Validate inputs
        if input_mode == "Upload Files" and not uploaded_files:
            st.error("❌ Please upload files first")
        elif input_mode == "Select from Folder" and not folder_files:
            st.error("❌ Please select a valid folder with code files")
        elif not os.path.exists(rules_path):
            st.error("❌ Rules file not found")
        else:
            # Process files
            with st.spinner("🔄 Reviewing code... Please wait..."):
                try:
                    # Prepare file paths
                    if input_mode == "Upload Files":
                        # Save uploaded files temporarily
                        temp_dir = Path("temp_uploads")
                        temp_dir.mkdir(exist_ok=True)
                        
                        file_paths = []
                        for uploaded_file in uploaded_files:
                            temp_path = temp_dir / uploaded_file.name
                            with open(temp_path, "wb") as f:
                                f.write(uploaded_file.getbuffer())
                            file_paths.append(str(temp_path))
                    else:
                        file_paths = [str(f) for f in folder_files]
                    
                    # Generate output path
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    output_dir = Path("output")
                    output_dir.mkdir(exist_ok=True)
                    output_path = output_dir / f"{timestamp}_review_report.json"
                    
                    # Prompt template
                    prompt = """
You are an expert ETL code reviewer specializing in PySpark and Python best practices on Databricks.

Review the following code against the rules provided below. For EVERY violation you find, return a JSON array of violation objects.

RULES:
{rules}

CODE TO REVIEW:
```
{code}
```

INSTRUCTIONS:
- Carefully check each rule against the code.
- For each violation found, extract the EXACT line(s) of code (maximum 2 lines) that cause the violation.
- Return ONLY a valid JSON array. No explanation, no markdown, no preamble.
- If no violations found, return an empty array: []
- Please do not fill the reviewer comment, that is a action for actual reviewer.

Each object in the array must have exactly these fields:
{{
  "rule_id": "<rule id e.g. PS001>",
  "rule_name": "<rule name>",
  "code_snippet": "<exact offending line(s) of code, max 2 lines>",
  "violation_reason": "<concise explanation of why this is a violation>",
  "severity_level": "<Critical|High|Medium|Low>",
  "reviewer_comment": ""
}}

Return ONLY the JSON array.
"""
                    
                    # Run review
                    output_file = review_files(
                        file_paths=file_paths,
                        rules_path=rules_path,
                        output_path=str(output_path),
                        prompt_template=prompt
                    )
                    
                    # Load results
                    with open(output_file, 'r') as f:
                        results = json.load(f)
                    
                    # Store in session state
                    st.session_state.review_results = results
                    st.session_state.output_file = output_file
                    
                    # Clean up temp files
                    if input_mode == "Upload Files":
                        import shutil
                        shutil.rmtree(temp_dir, ignore_errors=True)
                    
                    st.success(f"✅ Review complete! Found {len(results)} violation(s)")
                    st.balloons()
                    
                except Exception as e:
                    st.error(f"❌ Error during review: {e}")
                    import traceback
                    st.error(traceback.format_exc())

# ============================================================================
# RIGHT COLUMN - RESULTS SECTION
# ============================================================================
with right_col:
    st.header("📊 Review Results")
    
    if st.session_state.review_results is None:
        # Show placeholder when no results
        st.info("👈 Upload files or select a folder and click 'Review Code' to see results")
        
        # # Show sample preview
        # st.markdown("### 📋 Expected Output Format")
        # sample_data = {
        #     "s_no": [1, 2],
        #     "file_name": ["sample.py", "sample.py"],
        #     "rule_id": ["PS001", "PY001"],
        #     "rule_name": ["No collect() on DataFrames", "No hardcoded credentials"],
        #     "code_snippet": ["df.collect()", "password = 'admin123'"],
        #     "violation_reason": ["collect() loads entire dataset...", "Hardcoded credentials pose security risks..."],
        #     "severity_level": ["Critical", "Critical"],
        #     "reviewer_comment": ["", ""],
        #     "timestamp": ["2024-03-04 10:30:45", "2024-03-04 10:30:45"]
        # }
        # st.dataframe(pd.DataFrame(sample_data), use_container_width=True)
        
    else:
        results = st.session_state.review_results
        
        # Summary metrics
        st.markdown("### 📈 Summary")
        col1, col2, col3, col4 = st.columns(4)
        
        # Count by severity
        df = pd.DataFrame(results)
        severity_counts = df['severity_level'].value_counts()
        
        with col1:
            st.metric("Total Violations", len(results))
        with col2:
            critical = severity_counts.get('Critical', 0)
            st.metric("🔴 Critical", critical)
        with col3:
            high = severity_counts.get('High', 0)
            st.metric("🟠 High", high)
        with col4:
            medium = severity_counts.get('Medium', 0)
            st.metric("🟡 Medium", medium)
        
        st.markdown("---")
        
        # # Filters
        # st.markdown("### 🔍 Filter Results")
        # filter_col1, filter_col2, filter_col3 = st.columns(3)
        
        # with filter_col1:
        #     file_filter = st.multiselect(
        #         "Filter by File:",
        #         options=df['file_name'].unique(),
        #         default=df['file_name'].unique()
        #     )
        
        # with filter_col2:
        #     severity_filter = st.multiselect(
        #         "Filter by Severity:",
        #         options=['Critical', 'High', 'Medium', 'Low'],
        #         default=['Critical', 'High', 'Medium', 'Low']
        #     )
        
        # with filter_col3:
        #     rule_filter = st.multiselect(
        #         "Filter by Rule:",
        #         options=df['rule_name'].unique(),
        #         default=df['rule_name'].unique()
        #     )
        
        # # Apply filters
        # filtered_df = df[
        #     (df['file_name'].isin(file_filter)) &
        #     (df['severity_level'].isin(severity_filter)) &
        #     (df['rule_name'].isin(rule_filter))
        # ]
        
        st.markdown(f"### 📋 Violations ({len(df)} of {len(results)})")
        
        # Display dataframe with custom styling
        st.dataframe(
            df,
            use_container_width=True,
            height=400,
            column_config={
                "s_no": st.column_config.NumberColumn("S.No", width="small"),
                "file_name": st.column_config.TextColumn("File", width="medium"),
                "rule_id": st.column_config.TextColumn("Rule ID", width="small"),
                "rule_name": st.column_config.TextColumn("Rule Name", width="medium"),
                "code_snippet": st.column_config.TextColumn("Code Snippet", width="large"),
                "violation_reason": st.column_config.TextColumn("Reason", width="large"),
                "severity_level": st.column_config.TextColumn("Severity", width="small"),
                "reviewer_comment": st.column_config.TextColumn("Comment", width="medium"),
                "timestamp": st.column_config.TextColumn("Timestamp", width="medium")
            }
        )
        
        st.markdown("---")
        
        # Download section
        st.markdown("### 💾 Download Report")
        
        download_col1, download_col2, download_col3 = st.columns(3)
        
        with download_col1:
            # Download JSON
            json_data = json.dumps(results, indent=2)
            st.download_button(
                label="📥 Download JSON",
                data=json_data,
                file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True
            )
        
        with download_col2:
            # Download CSV
            csv_data = df.to_csv(index=False)
            st.download_button(
                label="📥 Download CSV",
                data=csv_data,
                file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with download_col3:
            # Download Excel
            from io import BytesIO
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Code Review', index=False)
            
            st.download_button(
                label="📥 Download Excel",
                data=buffer.getvalue(),
                file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        
        # Detailed violation view
        st.markdown("---")
        st.markdown("### 🔎 Detailed View")
        
        if len(df) > 0:
            selected_row = st.selectbox(
                "Select a violation to view details:",
                options=range(len(df)),
                format_func=lambda x: f"#{df.iloc[x]['s_no']} - {df.iloc[x]['rule_name']} ({df.iloc[x]['file_name']})"
            )
            
            if selected_row is not None:
                violation = df.iloc[selected_row]
                
                # Display detailed card
                severity_colors = {
                    'Critical': '#dc3545',
                    'High': '#fd7e14',
                    'Medium': '#ffc107',
                    'Low': '#28a745'
                }
                
                color = severity_colors.get(violation['severity_level'], '#6c757d')
                
                st.markdown(f"""
                <div style="border-left: 5px solid {color}; padding: 1rem; background-color: #f8f9fa; border-radius: 5px;">
                    <h4 style="margin-top: 0; color: {color};">{violation['severity_level']} - {violation['rule_name']}</h4>
                    <p><strong>Rule ID:</strong> {violation['rule_id']}</p>
                    <p><strong>File:</strong> {violation['file_name']}</p>
                    <p><strong>Code Snippet:</strong></p>
                    <pre style="background-color: #2d2d2d; color: #f8f8f2; padding: 1rem; border-radius: 5px; overflow-x: auto;">{violation['code_snippet']}</pre>
                    <p><strong>Violation Reason:</strong> {violation['violation_reason']}</p>
                    <p><strong>Reviewer Comment:</strong> {violation['reviewer_comment'] if violation['reviewer_comment'] else "No comment yet"}</p>
                    <p><strong>Timestamp:</strong> {violation['timestamp']}</p>
                </div>
                """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #6c757d; padding: 1rem;">
    <p>🔍 <strong>Yuvas Code Reviewer</strong> | Powered by Azure OpenAI</p>
    <p style="font-size: 0.8rem;">Review your PySpark and Python code for best practices and violations</p>
</div>
""", unsafe_allow_html=True)