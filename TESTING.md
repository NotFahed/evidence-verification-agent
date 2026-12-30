# QA & Edge-Case Testing Report — EvidenceVerify

*Tester:* Faheem Shahbaz (F2024376276)  
*Environment:* Live Streamlit Deployment (https://evidenceverify.streamlit.app)

| ID | Test Case | Input / Action | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| TC-01 | Short pasted text | Paste < 20 characters → click Use Pasted Text | Warning shown requiring at least one full sentence | [x] Pass |
| TC-02 | Empty pasted text | Leave text area blank → click Use Pasted Text | Warning prompts user to paste text first | [x] Pass |
| TC-03 | Sample corpus load | Click Load Sample Corpus | Indexed chunk count & readable Key topics: tags displayed | [x] Pass |
| TC-04 | Supported multi-part query | Starter Query 1 (solar power 2026 + HVDC lines) | Verified from Document, chunk citations & expandable trace | [x] Pass |
| TC-05 | Contradiction detection | Solar power capacity only reached 18% of total renewable generation in 2026. | Contradiction Detected badge & mismatch warning | [x] Pass |
| TC-06 | Out-of-scope blocking | What is the nuclear fusion reactor power output in Antarctica? | Insufficient Evidence (no hallucination) | [x] Pass |
| TC-07 | Document overview | Summarize the main topics and key points in this document. | DOCUMENT_OVERVIEW_SYNTHESIS rule in trace | [x] Pass |
| TC-08 | Dark / Light theme toggle | Click top-right hanging bulb ON and OFF | Smooth background switch; text & code tags readable in both modes | [x] Pass |
| TC-09 | Benchmark popover | Click Benchmark | Evaluation metrics and chart render clearly | [x] Pass |
| TC-10 | Report export | Click Export Report | Downloads valid cited verification_report.md | [x] Pass |

## Notes
- Verified high contrast on st.info (Key topics: code pills) across both Dark and Light modes.
- Verified Verification Trace & Logic Rules expander displays sub-queries, logic rules, confidence scores, and citations.
