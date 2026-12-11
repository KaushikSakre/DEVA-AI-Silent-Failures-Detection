"""Build reports/dataset_verification.csv from verified facts (links checked during research) + observed counts from the processed/ reports."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RAW, sha256

def obs(name):
    p = os.path.join(ROOT, "processed", name, "inspection_before_after.json")
    return json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}

def main_sha(paths):
    return ";".join(f"{os.path.basename(p)}={sha256(os.path.join(RAW, p))}" for p in paths if os.path.exists(os.path.join(RAW, p)))

R = []
def add(**k): R.append(k)

add(no=1, dataset="KramaBench", candidate_purpose="Multi-step analytical correctness", status="AVAILABLE (partial data download)",
    publication="Lai et al., KramaBench, arXiv:2506.06541 (2025)", repo="https://github.com/mitdbg/KramaBench", download="git clone https://github.com/mitdbg/KramaBench (workload/ + data/{archeology,legal,environment})",
    public="yes", version="git commit b2e0d77540263f8b6119f977fe79a8c4386b5a02 (main, fetched 2026-11-14)", license="NO LICENSE FILE in repo (GitHub API license endpoint 404) - redistribution of data NOT confirmed",
    records_observed="104 tasks; 631 subtasks (README says 633; one duplicated subtask id astronomy-easy-4-3)", columns="task: id, query, answer, answer_type, runtime, data_sources, subtasks, deepresearch_subset",
    ground_truth="yes - reference answers for tasks and subtasks (+ reference pipelines in repo)", official_splits="none (test-only benchmark); own stratified split used",
    baseline="RADAR 72.3 (full retrieval) / 74.7 (gold sources) overall on KramaBench; strongest baseline gains 35.9% / 28.8% relative (arXiv:2609.32528 abstract, Table 5). README leaderboard also lists DS-Guru etc.",
    deva="NO as-is: multi-file data lake + question answering; DEVA is single-table. Needs adapter.", used_in_base="Yes (RADAR)",
    evidence="https://github.com/mitdbg/KramaBench ; https://arxiv.org/abs/2506.06541 ; https://arxiv.org/abs/2609.32528",
    notes="Only archeology/legal/environment data (~40 MB) downloaded; astronomy/biomedical/wildfire data (>1.6 GB) skipped. Workloads for all 6 domains kept.", raw="raw/KramaBench",
    sha=main_sha(["KramaBench/workload/legal.json", "KramaBench/workload/environment.json", "KramaBench/workload/archeology.json"]), processed="KramaBench")
add(no=2, dataset="DA-Code", candidate_purpose="Data analysis code and tool execution", status="AVAILABLE (task configs + gold; source data not downloaded)",
    publication="Huang et al., DA-Code, EMNLP 2024, arXiv:2410.07331", repo="https://github.com/yiyihum/da-code", download="git (da_code/configs/task|eval) + gold.zip via Google Drive id 1WxcrijbCgdHzFSSSt2HVlkJqQrBWQ2IL (README link)",
    public="yes", version="git commit b211daf51fdc9b52d5087c9df28ac50191bcabed; gold.zip (244 MB) fetched 2026-11-14", license="MIT (repo LICENSE; GitHub API)",
    records_observed="500 tasks in task/all.jsonl and eval/eval_all.jsonl (ids match 1:1); 500 gold folders", columns="task: id,type,instruction,hardness,post_process ; eval: id,config,func,result,options",
    ground_truth="yes - gold outputs (gold.zip) + evaluator configs", official_splits="none; own stratified split by type x hardness",
    baseline="RADAR 52.9 on DA-Code (Table 5; +14.0% relative over strongest baseline). Original paper: best LLM 30.5% accuracy (arXiv:2410.07331 abstract).",
    deva="NO as-is: tasks require agentic code execution over source data (source zip not downloaded).", used_in_base="Yes (RADAR)",
    evidence="https://github.com/yiyihum/da-code ; https://arxiv.org/abs/2410.07331 ; https://arxiv.org/abs/2609.32528",
    notes="Earlier draft cited arXiv:2609.32528 as the DA-Code paper; that ID is RADAR (Fail Loudly). DA-Code paper is 2410.07331.", raw="raw/DA_Code",
    sha=main_sha(["DA_Code/da_code/configs/task/all.jsonl", "DA_Code/da_code/configs/eval/eval_all.jsonl", "DA_Code/drive/gold.zip"]), processed="DA-Code")
add(no=3, dataset="DABStep", candidate_purpose="Financial analytical reasoning", status="AVAILABLE (tasks + 24 MB context; larger 'context' claim in earlier draft not supported)",
    publication="Egg et al., DABstep, arXiv:2506.23719 (2025)", repo="https://huggingface.co/datasets/adyen/DABstep", download="https://huggingface.co/datasets/adyen/DABstep/resolve/main/data/tasks/all.jsonl (+dev.jsonl, data/context/*)",
    public="yes", version="HF sha c8782a6b91bd9d2e9dd1b03b02c0bd424c6602ae (fetched 2026-11-14)", license="CC-BY-4.0 (HF card + LICENSE file)",
    records_observed="all.jsonl 450 tasks (all with EMPTY answers); dev.jsonl 10 tasks with answers, 4 of whose ids are absent from all.jsonl; payments.csv 138,236 x 21", columns="task_id, question, answer, guidelines, level",
    ground_truth="PARTIAL - only 10 dev answers are public; test answers withheld (leaderboard scoring)", official_splits="yes: dev (10) vs default/test (answers hidden)",
    baseline="RADAR 52.4 overall on DABStep (Easy 80.6 / Hard 47.1; Table in arXiv:2609.32528); +59.3% relative over strongest baseline.",
    deva="Partly: payments.csv is a single table but tasks need fees.json/manual.md reasoning", used_in_base="Yes (RADAR)",
    evidence="https://huggingface.co/api/datasets/adyen/DABstep ; https://arxiv.org/abs/2506.23719 ; https://arxiv.org/abs/2609.32528",
    notes="User decision: skip the very large context claim. Actual context folder is ~24 MB (payments.csv 23.6 MB), so it was downloaded in full. Local scoring is impossible without the hidden answers.", raw="raw/DABStep",
    sha=main_sha(["DABStep/tasks/all.jsonl", "DABStep/tasks/dev.jsonl", "DABStep/context/payments.csv"]), processed="DABStep;DABStep_payments")
add(no=4, dataset="Stock Market Analysis Assistant trajectories (Pathak et al.)", candidate_purpose="Agent failure propagation", status="UNAVAILABLE - replaced by MAST-Data (#9 in this table)",
    publication="Pathak et al., Detecting Silent Failures in Multi-Agentic AI Trajectories, arXiv:2511.04032", repo="none found", download="none",
    public="no", version="n/a", license="n/a", records_observed="paper reports 4,275 trajectories (not downloadable)", columns="n/a", ground_truth="n/a", official_splits="n/a",
    baseline="paper reports XGBoost/SVDD accuracies (not reproducible without data); not copied here", deva="n/a", used_in_base="n/a (supporting paper)",
    evidence="https://arxiv.org/abs/2511.04032 (footnote: 'The dataset and curation pipeline will be released after paper acceptance')",
    notes="Replacement: MAST-Data (Cemri et al.), authentic public multi-agent traces with 14 failure-mode labels.", raw="-", sha="", processed="")
add(no=5, dataset="Research & Writing Assistant trajectories (Pathak et al.)", candidate_purpose="Cross-domain agent behavior", status="UNAVAILABLE - same release statement as #4; replaced by MAST-Data",
    publication="arXiv:2511.04032", repo="none found", download="none", public="no", version="n/a", license="n/a", records_observed="paper reports 894 trajectories (not downloadable)", columns="n/a",
    ground_truth="n/a", official_splits="n/a", baseline="not copied", deva="n/a", used_in_base="n/a", evidence="https://arxiv.org/abs/2511.04032", notes="See #4.", raw="-", sha="", processed="")
add(no=6, dataset="InfiAgent-DABench (DAEval)", candidate_purpose="Autonomous data analysis", status="AVAILABLE (dev set with labels)",
    publication="Hu et al., InfiAgent-DABench, ICML 2024, arXiv:2401.05507", repo="https://github.com/InfiAgent/InfiAgent ; https://huggingface.co/datasets/infiagent/DABench", download="https://huggingface.co/datasets/infiagent/DABench/resolve/main/da-dev-questions.jsonl (+labels, da-dev-tables/*)",
    public="yes", version="HF sha b455d578e30fee513abd79936cbdf7a6de026cb5 (fetched 2026-11-14)", license="Apache-2.0 (HF card; repo Apache-2.0)",
    records_observed="257 questions + 257 labels; 68 CSV tables in folder (52 referenced by questions, 16 not referenced)", columns="question: id,question,concepts,constraints,format,file_name,level ; label: id,common_answers",
    ground_truth="yes - closed-form answers (common_answers)", official_splits="dev (257 labelled) only; hidden test not released",
    baseline="Data Interpreter 94.93% (up from 75.9%) on InfiAgent-DABench (arXiv:2402.18679 abstract; version/subset of questions must be matched before claiming equality)",
    deva="YES (closest): single-table CSV questions", used_in_base="Yes (Data Interpreter)",
    evidence="https://huggingface.co/api/datasets/infiagent/DABench ; https://arxiv.org/abs/2401.05507 ; https://arxiv.org/abs/2402.18679",
    notes="Earlier draft quoted 311 validation questions; the downloaded release has 257. Two tables with spaces in file names initially failed to download (fixed, URL-encoding bug on our side).", raw="raw/InfiAgent_DABench",
    sha=main_sha(["InfiAgent_DABench/da-dev-questions.jsonl", "InfiAgent_DABench/da-dev-labels.jsonl"]), processed="InfiAgent-DABench")
add(no=7, dataset="Flights (AutoVal)", candidate_purpose="Data quality and validation", status="AVAILABLE (original Li et al. deep-web flight data; granularity differs from AutoVal's 147,640)",
    publication="Redyuk et al., EDBT 2021 (data from Li, Dong et al., PVLDB 6(2) 2012)", repo="http://lunadong.com/fusionDataSets.htm", download="https://lunadong.com/datasets/clean_flight.zip ; https://lunadong.com/datasets/flight_truth.zip",
    public="yes", version="no version tag; fetched 2026-11-14", license="NOT STATED on source page - redistribution unconfirmed",
    records_observed="776,067 source-level rows over 31 daily files; truth file 2,986 rows (AutoVal Table 2 reports 147,640 records / 31 partitions / 9 attrs)", columns="source, flight, sched_dep, actual_dep, dep_gate, sched_arr, actual_arr, arr_gate (8 raw columns)",
    ground_truth="PARTIAL - gold values for a sample of flights per day (flight_truth)", official_splits="31 daily partitions; no train/test split. AutoVal uses earlier partitions as history",
    baseline="AutoVal (Avg. KNN) confusion matrix on Flights (Table 4): TP 30 FP 0 FN 1 TN 29",
    deva="Partly: each partition is a single table; validation is the research question", used_in_base="Yes (AutoVal)",
    evidence="http://lunadong.com/fusionDataSets.htm ; https://edbt2021proceedings.github.io/docs/p79.pdf (Table 2, Table 4)",
    notes="Record-count mismatch vs AutoVal Table 2 is unexplained (different aggregation); we report our own observed counts and make no claim of identical records. Real errors per AutoVal: missing values 8-38%, wrong encoding 16%, incomplete datetime 95%.", raw="raw/AutoVal_Flights",
    sha=main_sha(["AutoVal_Flights/clean_flight.zip", "AutoVal_Flights/flight_truth.zip"]), processed="AutoVal_Flights")
add(no=8, dataset="FBPosts (AutoVal)", candidate_purpose="Data corruption and validation", status="AVAILABLE (official authors' repo)",
    publication="Redyuk et al., EDBT 2021", repo="https://github.com/sergred/automating-data-quality-validation-data", download="git clone (FBPosts_dirty.tsv, FBPosts_clean.tsv, FBPosts_dirty_shortened.tsv, partitions/)",
    public="yes", version="git commit 4a0952d4e9787f93fdb9beaa88ebf2cc9bf14ba6", license="Apache-2.0 (repo LICENSE)",
    records_observed="dirty 9,568 ; clean 1,589 ; dirty_shortened 1,589 ; 53 weekly partitions; 9,568+1,589 = 11,157 (matches AutoVal Table 2)", columns="line,page,week,num_likes,domain,outlet,title,description,contenttype,image,url,text,id,right_of_center (14)",
    ground_truth="yes - manually/semi-automatically cleaned version (OpenRefine) of the same records", official_splits="53 weekly partitions; no train/test split",
    baseline="AutoVal (Avg. KNN) Table 4 on FBPosts: TP 52 FP 0 FN 5 TN 47",
    deva="Partly: single-table text+metadata; detection is the research question", used_in_base="Yes (AutoVal)",
    evidence="https://github.com/sergred/automating-data-quality-validation-data ; https://edbt2021proceedings.github.io/docs/p79.pdf",
    notes="Pairs with clean counterpart: 1,589; of these 531 differ (contenttype 279, text 254 as observed). 7,979 dirty rows have no clean counterpart.", raw="raw/AutoVal_FBPosts",
    sha=main_sha(["AutoVal_FBPosts/FBPosts_dirty.tsv", "AutoVal_FBPosts/FBPosts_clean.tsv", "AutoVal_FBPosts/FBPosts_dirty_shortened.tsv"]), processed="AutoVal_FBPosts")
add(no=9, dataset="UCI Online Retail", candidate_purpose="Real-world tabular transformations", status="AVAILABLE",
    publication="D. Chen, Online Retail, UCI ML Repository, 2015, doi:10.24432/C5BW33", repo="https://archive.ics.uci.edu/dataset/352/online+retail", download="https://archive.ics.uci.edu/static/public/352/online+retail.zip",
    public="yes", version="UCI last_updated 2024-10-21 (API)", license="CC BY 4.0 (UCI)", records_observed="541,909 x 8", columns="InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country",
    ground_truth="NO task labels (transactional data); AutoVal injects synthetic errors", official_splits="none", baseline="AutoVal uses it with synthetic errors (305 partitions); published values are in figures only - not transcribed",
    deva="YES: single-table", used_in_base="Yes (AutoVal)", evidence="https://archive.ics.uci.edu/api/dataset?id=352 ; https://edbt2021proceedings.github.io/docs/p79.pdf",
    notes="AutoVal Table 2 lists it as 541,909 records / 305 partitions.", raw="raw/UCI_OnlineRetail", sha=main_sha(["UCI_OnlineRetail/online_retail.zip"]), processed="UCI_OnlineRetail")
add(no=10, dataset="Drug Reviews (AutoVal / Drugs.com)", candidate_purpose="Mixed text and tabular quality", status="AVAILABLE",
    publication="Graesser et al., Aspect-based sentiment analysis of drug reviews, DH'18 (UCI Drug Review Dataset (Drugs.com))", repo="https://archive.ics.uci.edu/ml/datasets/Drug+Review+Dataset+(Drugs.com)", download="https://archive.ics.uci.edu/ml/machine-learning-databases/00462/drugsCom_raw.zip",
    public="yes", version="legacy UCI path (HTTP 200, fetched 2026-11-14)", license="UNVERIFIED (UCI id-462 API/page returned 404/403 to automated fetch; UCI hosts datasets under CC BY 4.0 but not machine-confirmed for this one)",
    records_observed="train 161,297 ; test 53,766 ; 7 columns", columns="id, drugName, condition, review, rating, date, usefulCount",
    ground_truth="rating (1-10) is a native label; no corruption labels", official_splits="yes: drugsComTrain / drugsComTest",
    baseline="AutoVal: 161,297 records / 3,579 partitions with synthetic errors (matches train file size); numbers in figures only", deva="Partly: text + tabular single table", used_in_base="Yes (AutoVal)",
    evidence="https://archive.ics.uci.edu/ml/machine-learning-databases/00462/drugsCom_raw.zip ; https://edbt2021proceedings.github.io/docs/p79.pdf",
    notes="Observed corruption: 1,194 missing condition values; 1,171 condition values contain scraped HTML residue ('</span> users found this comment helpful.').", raw="raw/AutoVal_DrugReviews",
    sha=main_sha(["AutoVal_DrugReviews/drugsCom_raw.zip"]), processed="AutoVal_DrugReviews")
add(no=11, dataset="MAST-Data / MAD (replacement for #4-#5)", candidate_purpose="Trace-level multi-agent failure labels", status="AVAILABLE (replacement)",
    publication="Cemri et al., Why Do Multi-Agent LLM Systems Fail?, arXiv:2503.13657", repo="https://huggingface.co/datasets/mcemri/MAST-Data", download="https://huggingface.co/datasets/mcemri/MAST-Data/resolve/main/MAD_full_dataset.json",
    public="yes", version="fetched 2026-11-14", license="CC-BY-4.0 (HF card)", records_observed="1,642 traces; 7 MAS frameworks; 4 traces without annotations", columns="mas_name, llm_name, benchmark_name, trace_id, trace, mast_annotation (14 binary failure modes)",
    ground_truth="yes - 14 binary MAST failure-mode annotations per trace", official_splits="none (single file)", baseline="none directly comparable", deva="NO (multi-agent traces, not tabular); used for detector training/validation",
    used_in_base="No (supplementary)", evidence="https://huggingface.co/api/datasets/mcemri/MAST-Data ; https://arxiv.org/abs/2503.13657", notes="90 (mas|benchmark|llm|trace_id) keys repeat (180 rows).", raw="raw/MAST_Data",
    sha=main_sha(["MAST_Data/MAD_full_dataset.json"]), processed="MAST_Data")

cols = ["no", "dataset", "candidate_purpose", "status", "publication", "repo", "download", "public", "version", "license", "records_observed", "columns", "ground_truth", "official_splits", "baseline", "deva", "used_in_base", "evidence", "notes", "raw", "sha", "processed"]
os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
with open(os.path.join(ROOT, "reports", "dataset_verification.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(R)
print("rows", len(R))
