
import streamlit as st
import pandas as pd
import plotly.express as px
import datetime
import uuid
import time
import io

# --- Page Configuration ---
st.set_page_config(page_title="LedgerPro", page_icon="💼", layout="wide")

# --- Helper Functions ---
def number_to_words(num):
    if num == 0:
        return 'Zero Rupees Only'
    
    a = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen']
    b = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']
    
    def format_num(n):
        if n < 20: return a[n]
        if n < 100: return b[n // 10] + (' ' + a[n % 10] if n % 10 != 0 else '')
        if n < 1000: return a[n // 100] + ' Hundred' + (' and ' + format_num(n % 100) if n % 100 != 0 else '')
        if n < 100000: return format_num(n // 1000) + ' Thousand' + (' ' + format_num(n % 1000) if n % 1000 != 0 else '')
        if n < 10000000: return format_num(n // 100000) + ' Lakh' + (' ' + format_num(n % 100000) if n % 100000 != 0 else '')
        return format_num(n // 10000000) + ' Crore' + (' ' + format_num(n % 10000000) if n % 10000000 != 0 else '')
    
    return format_num(int(num)) + ' Rupees Only'

# --- State Initialization ---
if 'transactions' not in st.session_state:
    st.session_state.transactions = []

if 'company_profile' not in st.session_state:
    st.session_state.company_profile = {'name': 'My Business Name', 'logo': None}

if 'vendors' not in st.session_state:
    st.session_state.vendors = [
        {'id': 'V-1', 'name': 'General Customer', 'type': 'customer', 'phone': '0000000000', 'address': 'Local', 'gst': 'N/A'},
        {'id': 'V-2', 'name': 'Global Tech Supplies', 'type': 'vendor', 'phone': '9876543210', 'address': 'Mumbai', 'gst': '27AAAAA0000A1Z5'}
    ]

if 'itr_data' not in st.session_state:
    st.session_state.itr_data = None

if 'proj_input' not in st.session_state:
    st.session_state.proj_input = {'baseTurnover': 0.0, 'netProfitMargin': 15.0, 'growthRate': 20.0}

# Constants
PAYMENT_MODES = ['Cash', 'NEFT', 'RTGS', 'UPI', 'Debit Card', 'Credit Card', 'Credit', 'Debit']
BANK_MODES = ['NEFT', 'RTGS', 'UPI', 'Debit Card', 'Credit Card']
EXPENSE_CATEGORIES = ['Office Rent', 'Electricity', 'Tea & Refreshments', 'Stationery', 'Marketing', 'Maintenance', 'Internet', 'Travel']

# --- Computed Data ---
def calculate_balances():
    cash = bank = receivables = payables = 0
    for t in st.session_state.transactions:
        # Determine vendor type
        party_type = 'customer'
        for v in st.session_state.vendors:
            if v['name'] == t['party']:
                party_type = v['type']
                break
                
        is_pending = t['paymentStatus'] == 'pending' or t['mode'] in ['Credit', 'Debit']
        is_cash_in = is_cash_out = False

        if t['type'] == 'sale':
            if not is_pending: is_cash_in = True
            else: receivables += t['total']
        elif t['type'] == 'purchase':
            if not is_pending: is_cash_out = True
            else: payables += t['total']
        elif t['type'] in ['expense', 'salary']:
            is_cash_out = True
        elif t['type'] == 'clearing':
            if party_type == 'customer':
                is_cash_in = True; receivables -= t['total']
            else:
                is_cash_out = True; payables -= t['total']
        elif t['type'] == 'bank_deposit':
            cash -= t['total']; bank += t['total']
        elif t['type'] == 'bank_withdrawal':
            cash += t['total']; bank -= t['total']

        if is_cash_in:
            if t['mode'] == 'Cash': cash += t['total']
            else: bank += t['total']
        if is_cash_out:
            if t['mode'] == 'Cash': cash -= t['total']
            else: bank -= t['total']
            
    return {'cash': cash, 'bank': bank, 'receivables': receivables, 'payables': payables}

def calculate_stock():
    stock = {}
    for t in st.session_state.transactions:
        if t['type'] == 'purchase' and 'items' in t:
            for item in t['items']:
                cat = item['Category']
                if cat not in stock: stock[cat] = {'qty': 0, 'value': 0}
                stock[cat]['qty'] += item['Qty']
                stock[cat]['value'] += (item['Qty'] * item['Rate'])
        if t['type'] == 'sale' and 'items' in t:
            for item in t['items']:
                cat = item['Category']
                if cat not in stock: stock[cat] = {'qty': 0, 'value': 0}
                stock[cat]['qty'] -= item['Qty']
    return stock

# --- Sidebar Navigation ---
st.sidebar.title(f"💼 LEDGER PRO")
st.sidebar.subheader("Navigation")

tabs = {
    "Business Dashboard": "dashboard",
    "Unified Entry Portal": "entry",
    "Sales Register": "sales",
    "Purchase Register": "purchases",
    "Cash Book": "cash",
    "Bank Book": "bank",
    "Clearing Book": "clearing",
    "Daily Expense": "expenses",
    "Salary Register": "salary",
    "Live Stock": "stock",
    "ITR Converter": "itr",
    "Projections": "projections",
    "Business Reports": "reports",
    "Settings": "settings"
}

selection = st.sidebar.radio("Go to", list(tabs.keys()))
active_tab = tabs[selection]

# Calculate global balances to show in header
balances = calculate_balances()
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    st.header(selection.upper())
with col2:
    st.success(f"💶 Cash: ₹{balances['cash']:,.2f}")
with col3:
    st.info(f"🏦 Bank: ₹{balances['bank']:,.2f}")
st.divider()

# --- Main Views ---

if active_tab == 'dashboard':
    # Metrics
    stock_summary = calculate_stock()
    inventory_val = sum(v['value'] for v in stock_summary.values())
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Receivables", f"₹{balances['receivables']:,.2f}")
    m2.metric("Total Payables", f"₹{balances['payables']:,.2f}", delta_color="inverse")
    m3.metric("Inventory Value", f"₹{inventory_val:,.2f}")
    m4.metric("Total Transactions", len(st.session_state.transactions))
    
    st.write("---")
    
    # Charts
    if st.session_state.transactions:
        df = pd.DataFrame(st.session_state.transactions)
        
        c1, c2 = st.columns([2, 1])
        
        with c1:
            st.subheader("Income vs Expenses")
            chart_df = df[df['type'].isin(['sale', 'purchase', 'expense'])]
            if not chart_df.empty:
                daily = chart_df.groupby(['date', 'type'])['total'].sum().unstack().fillna(0).reset_index()
                # Ensure columns exist
                for col in ['sale', 'purchase', 'expense']:
                    if col not in daily.columns: daily[col] = 0
                
                fig = px.line(daily, x='date', y=['sale', 'purchase', 'expense'], 
                              labels={'value': 'Amount (₹)', 'date': 'Date', 'variable': 'Type'},
                              color_discrete_map={'sale': '#10b981', 'purchase': '#f43f5e', 'expense': '#8b5cf6'})
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No sales, purchase, or expense data for chart.")

        with c2:
            st.subheader("Expense Breakdown")
            exp_items = []
            for t in st.session_state.transactions:
                if t['type'] == 'expense' and 'items' in t:
                    for item in t['items']:
                        exp_items.append({'Category': item['Category'], 'Value': item['Qty'] * item['Rate']})
            if exp_items:
                exp_df = pd.DataFrame(exp_items).groupby('Category')['Value'].sum().reset_index()
                fig_pie = px.pie(exp_df, values='Value', names='Category', hole=0.4)
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.info("No expenses recorded yet.")
                
        st.subheader("Recent Transactions")
        recent_df = df[['date', 'id', 'type', 'party', 'total']].sort_values(by='date', ascending=False).head(10)
        st.dataframe(recent_df, use_container_width=True, hide_index=True)
    else:
        st.info("No transactions yet. Go to Unified Entry Portal to add some!")

elif active_tab == 'entry':
    st.subheader("Unified Entry Form")
    
    # Form variables
    col1, col2, col3 = st.columns(3)
    entry_date = col1.date_input("Date", datetime.date.today())
    entry_type = col2.selectbox("Entry Type", ["sale", "purchase", "expense", "salary", "clearing", "bank_deposit", "bank_withdrawal"])
    
    is_bank_txn = entry_type in ["bank_deposit", "bank_withdrawal"]
    is_inventory = entry_type in ["sale", "purchase"]
    
    party = mode = payment_status = gst_type = None
    gst_rate = 0
    
    if not is_bank_txn:
        party = col3.selectbox("Account / Party", [v['name'] for v in st.session_state.vendors])
        c1, c2, c3 = st.columns(3)
        if is_inventory:
            gst_type = c1.selectbox("Tax Type", ["GST", "Non-GST"])
            if gst_type == "GST":
                gst_rate = c1.selectbox("Applicable GST %", [0, 5, 12, 18, 28], index=3)
        mode = c2.selectbox("Mode", PAYMENT_MODES)
        payment_status = c3.selectbox("Status", ["done", "pending"])
    
    # Items DataFrame for the editor
    items_default = pd.DataFrame([{"Category": "General" if entry_type != 'expense' else EXPENSE_CATEGORIES[0], "Description": "", "Qty": 1, "Rate": 0.0}])
    
    bank_amount = 0.0
    bank_desc = ""
    edited_items = None
    
    if is_bank_txn:
        st.info("Bank Transfer Details")
        b1, b2 = st.columns(2)
        bank_amount = b1.number_input("Transfer Amount (₹)", min_value=0.0, value=0.0)
        bank_desc = b2.text_input("Remarks / Ref No.")
    else:
        st.write("### Items")
        # Streamlit Data Editor acts as a dynamic grid
        edited_items = st.data_editor(items_default, num_rows="dynamic", use_container_width=True, key="item_editor")
        
    # Calculate Totals
    subtotal = 0
    gst_amount = 0
    total = 0
    
    if is_bank_txn:
        subtotal = bank_amount
        total = bank_amount
    else:
        for idx, row in edited_items.iterrows():
            subtotal += (row['Qty'] * row['Rate'])
        if is_inventory and gst_type == "GST":
            gst_amount = subtotal * (gst_rate / 100)
        total = subtotal + gst_amount

    st.write("---")
    t1, t2, t3 = st.columns(3)
    t1.metric("Subtotal", f"₹{subtotal:,.2f}")
    if is_inventory and gst_type == "GST":
        t2.metric("GST Amount", f"₹{gst_amount:,.2f}")
    t3.metric("Total", f"₹{total:,.2f}")

    if st.button("Post Transaction", type="primary", use_container_width=True):
        if not is_bank_txn and not party:
            st.error("Select an Account/Party.")
        elif is_bank_txn and bank_amount <= 0:
            st.error("Enter a valid amount.")
        else:
            party_details = next((v for v in st.session_state.vendors if v['name'] == party), {})
            
            new_txn = {
                "id": f"TXN-{uuid.uuid4().hex[:8].upper()}",
                "date": str(entry_date),
                "type": entry_type,
                "party": "Self (Bank Transfer)" if is_bank_txn else party,
                "mode": "Cash" if is_bank_txn else mode,
                "paymentStatus": "done" if is_bank_txn else payment_status,
                "gstType": gst_type,
                "gstRate": gst_rate,
                "subtotal": subtotal,
                "gstAmount": gst_amount,
                "total": total,
                "address": party_details.get('address', ''),
                "gstin": party_details.get('gst', ''),
                "phone": party_details.get('phone', '')
            }
            
            if is_bank_txn:
                new_txn["items"] = [{"Category": "Cash Deposit" if entry_type == 'bank_deposit' else "Cash Withdrawal", "Description": bank_desc, "Qty": 1, "Rate": total}]
            else:
                new_txn["items"] = edited_items.to_dict('records')
                
            st.session_state.transactions.insert(0, new_txn)
            st.success("Entry Recorded Successfully!")

# --- Registers (Sales, Purchase, Cash, etc.) ---
elif active_tab in ['sales', 'purchases', 'expenses', 'salary', 'clearing', 'cash', 'bank']:
    title_map = {
        'sales': 'Sales Register', 'purchases': 'Purchase Register', 
        'expenses': 'Daily Expense Ledger', 'salary': 'Employee Salary Register',
        'clearing': 'Debit/Credit Clearing Book', 'cash': 'Cash Book Register',
        'bank': 'Bank Transaction Register'
    }
    
    st.subheader(title_map[active_tab])
    
    df = pd.DataFrame(st.session_state.transactions)
    if not df.empty:
        if active_tab == 'cash':
            # Filter cash transactions
            df = df[(df['type'].isin(['bank_deposit', 'bank_withdrawal'])) | 
                    ((df['paymentStatus'] != 'pending') & (~df['mode'].isin(['Credit', 'Debit'])) & (df['mode'] == 'Cash'))]
        elif active_tab == 'bank':
            # Filter bank transactions
            df = df[(df['type'].isin(['bank_deposit', 'bank_withdrawal'])) | 
                    ((df['paymentStatus'] != 'pending') & (~df['mode'].isin(['Credit', 'Debit'])) & (df['mode'].isin(BANK_MODES)))]
        else:
            # Standard type filtering (remove 's' or 'es' plural mappings roughly)
            filter_type = active_tab
            if filter_type == 'sales': filter_type = 'sale'
            if filter_type == 'purchases': filter_type = 'purchase'
            if filter_type == 'expenses': filter_type = 'expense'
            
            df = df[df['type'] == filter_type]
            
        if not df.empty:
            st.dataframe(df[['date', 'id', 'party', 'mode', 'paymentStatus', 'gstType', 'total']], use_container_width=True)
        else:
            st.info("No records found for this register.")
    else:
        st.info("No records found.")

elif active_tab == 'stock':
    st.subheader("Live Stock Register")
    stock_details = calculate_stock()
    
    if stock_details:
        stock_list = []
        for name, data in stock_details.items():
            stock_list.append({
                "Item Name": name,
                "Current Balance (Qty)": data['qty'],
                "Est. Value (₹)": data['value']
            })
        st.dataframe(pd.DataFrame(stock_list), use_container_width=True)
    else:
        st.info("No stock records found.")

elif active_tab == 'itr':
    st.subheader("Income Tax Return (ITR) Converter")
    st.write("Upload your filed ITR PDF to automatically generate Balance Sheet, P&L, and Computation statements.")
    
    uploaded_file = st.file_uploader("Choose ITR PDF file", type="pdf")
    if uploaded_file is not None:
        if st.button("Process ITR Data"):
            with st.spinner("Extracting Data using OCR..."):
                time.sleep(2) # Simulate processing
                st.session_state.itr_data = {
                    "filename": uploaded_file.name,
                    "ay": "2024-25", "fy": "2023-24",
                    "turnover": 2550000, "purchases": 1200000,
                    "directExpenses": 150000, "indirectExpenses": 450000,
                    "capital": 1500000, "creditors": 350000, "debtors": 420000,
                    "cashBank": 550000, "fixedAssets": 1000000,
                    "drawings": 120000, "otherLiabilities": 80000,
                    "closingStock": 450000
                }
                # Auto-fill projections
                st.session_state.proj_input['baseTurnover'] = 2550000
                st.success("ITR Processed Successfully!")
                
    if st.session_state.itr_data:
        itr = st.session_state.itr_data
        st.write("---")
        st.header(f"Generated Statements for FY {itr['fy']}")
        
        # P&L
        st.subheader("Trading & Profit & Loss Account")
        pl_data = {
            "Particulars (Dr.)": ["To Purchases", "To Direct Expenses", "To Indirect Expenses", "To Net Profit"],
            "Amount (Dr.)": [f"₹{itr['purchases']:,}", f"₹{itr['directExpenses']:,}", f"₹{itr['indirectExpenses']:,}", f"₹{itr['turnover'] + itr['closingStock'] - itr['purchases'] - itr['directExpenses'] - itr['indirectExpenses']:,}"],
            "Particulars (Cr.)": ["By Sales / Turnover", "By Closing Stock", "", ""],
            "Amount (Cr.)": [f"₹{itr['turnover']:,}", f"₹{itr['closingStock']:,}", "", ""]
        }
        st.table(pd.DataFrame(pl_data))

elif active_tab == 'projections':
    st.subheader("Business Projections & Estimates")
    
    col1, col2, col3 = st.columns(3)
    base_turnover = col1.number_input("Base Year Turnover (₹)", value=float(st.session_state.proj_input['baseTurnover']))
    growth_rate = col2.number_input("Expected Growth/Year (%)", value=float(st.session_state.proj_input['growthRate']))
    margin = col3.number_input("Est. Net Profit Margin (%)", value=float(st.session_state.proj_input['netProfitMargin']))
    
    # Save back to state
    st.session_state.proj_input = {'baseTurnover': base_turnover, 'netProfitMargin': margin, 'growthRate': growth_rate}
    
    if base_turnover > 0:
        y0_sales = base_turnover
        y0_profit = y0_sales * (margin / 100)
        
        y1_sales = y0_sales * (1 + (growth_rate / 100))
        y1_profit = y1_sales * (margin / 100)
        
        y2_sales = y1_sales * (1 + (growth_rate / 100))
        y2_profit = y2_sales * (margin / 100)
        
        proj_df = pd.DataFrame({
            "Particulars": ["Turnover / Gross Receipts", "Estimated Net Profit", "Est. Tax (10%)"],
            "Base Year": [f"₹{y0_sales:,.0f}", f"₹{y0_profit:,.0f}", f"₹{y0_profit * 0.1:,.0f}"],
            "Projected Year 1": [f"₹{y1_sales:,.0f}", f"₹{y1_profit:,.0f}", f"₹{y1_profit * 0.1:,.0f}"],
            "Projected Year 2": [f"₹{y2_sales:,.0f}", f"₹{y2_profit:,.0f}", f"₹{y2_profit * 0.1:,.0f}"]
        })
        
        st.table(proj_df)

elif active_tab == 'reports':
    st.subheader("Dynamic Business Reports")
    
    r1, r2, r3 = st.columns(3)
    start_date = r1.date_input("Start Date", datetime.date(2023, 1, 1))
    end_date = r2.date_input("End Date", datetime.date.today())
    report_type = r3.selectbox("Report Type", ["Summary (P&L)", "Sales Book", "Purchase Book"])
    
    df = pd.DataFrame(st.session_state.transactions)
    if not df.empty:
        # Filter by date
        df['date_obj'] = pd.to_datetime(df['date']).dt.date
        mask = (df['date_obj'] >= start_date) & (df['date_obj'] <= end_date)
        filtered_df = df.loc[mask]
        
        if not filtered_df.empty:
            if report_type == "Sales Book":
                res = filtered_df[filtered_df['type'] == 'sale'][['date', 'id', 'party', 'subtotal', 'gstAmount', 'total']]
            elif report_type == "Purchase Book":
                res = filtered_df[filtered_df['type'] == 'purchase'][['date', 'id', 'party', 'subtotal', 'gstAmount', 'total']]
            else: # Summary
                summary = filtered_df.groupby('type')['total'].sum().reset_index()
                res = summary
                
            st.dataframe(res, use_container_width=True)
            
            # Export to CSV
            csv = res.to_csv(index=False).encode('utf-8')
            st.download_button("Download Report (CSV)", csv, f"{report_type.replace(' ', '_')}.csv", "text/csv", key='download-csv')
        else:
            st.warning("No data found for the selected date range.")
    else:
        st.info("No transaction data available to generate reports.")

elif active_tab == 'settings':
    st.subheader("Company Settings")
    
    new_name = st.text_input("Company Name", value=st.session_state.company_profile['name'])
    st.session_state.company_profile['name'] = new_name
    
    uploaded_logo = st.file_uploader("Company Header / Logo", type=['png', 'jpg', 'jpeg'])
    if uploaded_logo:
        st.session_state.company_profile['logo'] = uploaded_logo.read()
        st.image(st.session_state.company_profile['logo'], width=200)
    
    st.write("Vendor/Customer Management")
    vendors_df = pd.DataFrame(st.session_state.vendors)
    edited_vendors = st.data_editor(vendors_df, num_rows="dynamic", use_container_width=True)
    
    if st.button("Save Settings", type="primary"):
        st.session_state.vendors = edited_vendors.to_dict('records')
        st.success("Settings saved successfully!")