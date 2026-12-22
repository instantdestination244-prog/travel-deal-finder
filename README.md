# Travel Deal Finder MVP

This is a local Streamlit prototype for a Delhi-origin travel deal research and marketing workflow.

## Run it
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Run: `pip install -r requirements.txt`
4. Run: `streamlit run app.py`

## Important
- The flight and hotel prices are mock/demo values.
- This prototype does NOT query live suppliers, book travel, or publish social posts.
- Do not advertise demo prices.
- Add supplier adapters only after obtaining API credentials and permission.
- Store API keys in environment variables / Streamlit secrets, never in source code.

## Suggested next integrations
- Flights: Duffel or your existing Indian consolidator.
- Hotels: Hotelbeds evaluation API, Expedia Rapid after partner approval, or your contracted B2B portal.
- Workflow: n8n.
- Database: Supabase.
- Creative: Canva.
- Publishing: Meta Graph API or a connected publishing provider, with human approval.
