import streamlit as st
import sqlite3
from datetime import datetime, date
import pandas as pd

# -----------------------------------------
# STREAMLIT CONFIG + STYLING
# -----------------------------------------
st.set_page_config(
    page_title="St. Joseph Parish System",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
        .main-title {
            text-align: center;
            font-size: 30px;
            font-weight: bold;
            margin-bottom: 20px;
        }
        .sub-title {
            font-size: 20px;
            margin-top: 15px;
            font-weight: 600;
        }
        .stButton>button {
            width: 100%;
            border-radius: 8px;
            font-weight: bold;
        }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">St. Joseph Parish Automation System</div>', unsafe_allow_html=True)

# -----------------------------------------
# DATABASE CONNECTION
# -----------------------------------------
DB_PATH = "/root/projects/st-joseph-parish-automation/st_Joseph_parish.db"

def get_connection():
    """Create database connection"""
    return sqlite3.connect(DB_PATH, check_same_thread=False)

# Test database connection
try:
    conn = get_connection()
    conn.close()
    st.sidebar.success("✅ Database connected")
except Exception as e:
    st.sidebar.error(f"❌ Database error: {str(e)}")

# -----------------------------------------
# TABS SETUP
# -----------------------------------------
tab1, tab2 = st.tabs(["📝 Member Registration", "🛡️ Admin Dashboard"])

# -----------------------------------------
# TAB 1: MEMBER REGISTRATION
# -----------------------------------------
with tab1:
    st.markdown('<div class="sub-title">Parishioner Registration Form</div>', unsafe_allow_html=True)
    st.write("Please fill in your details below to register as a parishioner.")

    # Input fields
    full_name = st.text_input("Full Name *")
    gender = st.selectbox("Gender *", ["Male", "Female"])
    
    society_options = [
        "Choir", "Legion of Mary", "Catholic Men Organization (CMO)",
        "Catholic Women Organization (CWO)", "CYON",
        "Catholic Charismatic Renewal", "Lectors / Readers Association",
        "Altar Servers / Mass Servers", "Church Wardens / Ushers",
        "None / Not in any society",
        "Sacred Heart of Jesus Society", "Block Rosary Crusade",
        "St. Vincent de Paul Society", "Holy Childhood Association"
    ]
    group_name = st.selectbox("Society / Parish Group *", society_options)
    
    dob = st.date_input("Date of Birth *", 
                       min_value=date(1900, 1, 1), 
                       max_value=date.today(),
                       value=date(1990, 1, 1))
    
    married = st.checkbox("Married?")
    
    wedding_anniv = None
    if married:
        wedding_anniv = st.date_input("Wedding Anniversary", 
                                     min_value=date(1950, 1, 1),
                                     max_value=date.today(),
                                     value=date(2000, 1, 1))
    
    phone_number = st.text_input("Phone Number")
    whatsapp_number = st.text_input("WhatsApp Number (Required) *")

    # Submit button
    if st.button("Submit Registration", type="primary"):
        if not full_name or not whatsapp_number:
            st.error("⚠️ Full Name and WhatsApp Number are required.")
        else:
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO members (full_name, gender, group_name, dob, wedding_anniv, phone_number, whatsapp_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    full_name, gender, group_name,
                    dob.strftime("%Y-%m-%d"),
                    wedding_anniv.strftime("%Y-%m-%d") if wedding_anniv else None,
                    phone_number, whatsapp_number
                ))
                conn.commit()
                conn.close()
                st.success("✅ Registration successful!")
                st.balloons()
            except Exception as e:
                st.error(f"❌ Registration failed: {str(e)}")

# -----------------------------------------
# TAB 2: ADMIN DASHBOARD
# -----------------------------------------
with tab2:
    st.markdown('<div class="sub-title">Admin Login</div>', unsafe_allow_html=True)
    st.write("Authorized parish administrators only.")

    password = st.text_input("Enter admin password", type="password", key="admin_password")

    if password == "admin123":
        st.success("✅ Access granted")
        st.markdown('<div class="sub-title">Welcome, Admin</div>', unsafe_allow_html=True)

        sub_tab = st.radio("Choose a section:", 
                           ["View Members", "Manage Admins", "Upcoming Birthdays", "Announcements", "Message Log"],
                           horizontal=True)

        conn = get_connection()
        cursor = conn.cursor()

        # -----------------------------------------
        # SUBTAB 1: VIEW MEMBERS
        # -----------------------------------------
        if sub_tab == "View Members":
            st.subheader("📋 Registered Parishioners")

            try:
                df = pd.read_sql_query("""
                    SELECT id, full_name, gender, group_name, dob, wedding_anniv, 
                           phone_number, whatsapp_number, created_at 
                    FROM members 
                    ORDER BY created_at DESC
                """, conn)
                
                if not df.empty:
                    search_term = st.text_input("🔍 Search by name or group:")
                    if search_term:
                        df = df[df.apply(lambda row: search_term.lower() in str(row).lower(), axis=1)]

                    st.dataframe(
                        df.sort_values(by=["group_name", "full_name"]),
                        use_container_width=True,
                        hide_index=True
                    )
                    st.info(f"📊 Total members: {len(df)}")
                    
                    # Export option
                    csv = df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Members Data (CSV)",
                        data=csv,
                        file_name=f"parish_members_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
                    
                    # Delete member section
                    st.markdown("---")
                    st.markdown("### 🗑️ Delete Member")
                    st.warning("⚠️ Warning: This action cannot be undone!")
                    
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        member_to_delete = st.selectbox(
                            "Select member to delete",
                            options=df['id'].tolist(),
                            format_func=lambda x: f"ID: {x} - {df[df['id']==x]['full_name'].values[0]}"
                        )
                    with col2:
                        st.write("")
                        st.write("")
                        if st.button("🗑️ Delete", type="secondary"):
                            try:
                                cursor.execute("DELETE FROM members WHERE id = ?", (member_to_delete,))
                                conn.commit()
                                st.success(f"✅ Member deleted successfully!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Error deleting member: {str(e)}")
                else:
                    st.info("ℹ️ No members registered yet.")
            except Exception as e:
                st.error(f"❌ Error loading members: {str(e)}")

        # -----------------------------------------
        # SUBTAB 2: MANAGE ADMINS
        # -----------------------------------------
        elif sub_tab == "Manage Admins":
            st.subheader("👥 Dashboard Recipients (Admins)")
            
            try:
                admin_df = pd.read_sql_query("""
                    SELECT id, full_name, whatsapp_number, is_active, created_at 
                    FROM admins 
                    ORDER BY created_at DESC
                """, conn)

                if not admin_df.empty:
                    # Show active/inactive status
                    admin_df['status'] = admin_df['is_active'].apply(lambda x: '✅ Active' if x == 1 else '❌ Inactive')
                    st.dataframe(admin_df[['id', 'full_name', 'whatsapp_number', 'status', 'created_at']], 
                                use_container_width=True, hide_index=True)
                else:
                    st.info("ℹ️ No admins added yet.")

                st.markdown("### ➕ Add New Admin")
                
                with st.form("add_admin_form"):
                    new_name = st.text_input("Admin Full Name")
                    new_phone = st.text_input("Admin WhatsApp Number")
                    is_active = st.checkbox("Active", value=True)
                    add_admin = st.form_submit_button("Add Admin")
                    
                    if add_admin:
                        if not new_name or not new_phone:
                            st.error("⚠️ Please fill in both fields.")
                        else:
                            cursor.execute("""
                                INSERT INTO admins (full_name, whatsapp_number, is_active) 
                                VALUES (?, ?, ?)
                            """, (new_name, new_phone, 1 if is_active else 0))
                            conn.commit()
                            st.success("✅ Admin added successfully!")
                            st.rerun()
            except Exception as e:
                st.error(f"❌ Error managing admins: {str(e)}")

        # -----------------------------------------
        # SUBTAB 3: UPCOMING BIRTHDAYS
        # -----------------------------------------
        elif sub_tab == "Upcoming Birthdays":
            st.subheader("🎂 Upcoming Birthdays")

            option = st.radio("Select view:", ["Next 7 Days", "This Month", "Custom Range"], horizontal=True)

            try:
                today = date.today()
                df = pd.read_sql_query("""
                    SELECT full_name, group_name, dob, whatsapp_number 
                    FROM members 
                    WHERE dob IS NOT NULL AND dob != ''
                """, conn)

                if not df.empty:
                    df['dob'] = pd.to_datetime(df['dob'], errors='coerce')
                    df = df.dropna(subset=['dob'])
                    
                    df['dob_this_year'] = df['dob'].apply(lambda d: d.replace(year=today.year))
                    df['days_until'] = (df['dob_this_year'] - pd.Timestamp(today)).dt.days
                    
                    # Adjust for birthdays that already passed this year
                    df.loc[df['days_until'] < 0, 'days_until'] += 365

                    if option == "Next 7 Days":
                        filtered = df[(df['days_until'] >= 0) & (df['days_until'] <= 7)]
                    elif option == "This Month":
                        filtered = df[df['dob_this_year'].dt.month == today.month]
                    else:  # Custom Range
                        days = st.slider("Select number of days ahead:", 1, 90, 30)
                        filtered = df[(df['days_until'] >= 0) & (df['days_until'] <= days)]

                    if not filtered.empty:
                        filtered = filtered.sort_values(by='days_until')
                        display_df = filtered[['full_name', 'group_name', 'dob', 'days_until', 'whatsapp_number']].copy()
                        display_df['dob'] = pd.to_datetime(display_df['dob']).dt.strftime('%B %d, %Y')
                        st.dataframe(display_df, use_container_width=True, hide_index=True)
                        st.success(f"🎉 Found {len(filtered)} upcoming birthday(s)")
                        
                        # Export birthdays
                        csv = display_df.to_csv(index=False)
                        st.download_button(
                            label="📥 Download Birthday List (CSV)",
                            data=csv,
                            file_name=f"upcoming_birthdays_{datetime.now().strftime('%Y%m%d')}.csv",
                            mime="text/csv"
                        )
                    else:
                        st.info("ℹ️ No upcoming birthdays found in this range.")
                else:
                    st.info("ℹ️ No members with birthdays available.")
            except Exception as e:
                st.error(f"❌ Error loading birthdays: {str(e)}")

        # -----------------------------------------
        # SUBTAB 4: ANNOUNCEMENTS
        # -----------------------------------------
        elif sub_tab == "Announcements":
            st.subheader("📢 Parish Announcements")
            
            st.info("💡 Note: Announcements will be logged and sent via n8n automation workflow")

            with st.form("announcement_form"):
                announcement = st.text_area("Type your announcement message here", height=150)
                message_type = st.selectbox("Message Type", ["announcement", "birthday", "dashboard"])
                send_announcement = st.form_submit_button("💾 Save & Queue Announcement")
                
                if send_announcement:
                    if not announcement.strip():
                        st.warning("⚠️ Please type a message before saving.")
                    else:
                        try:
                            # Insert into messages_log with proper structure
                            cursor.execute("""
                                INSERT INTO messages_log 
                                (message_type, recipient_name, recipient_number, status, meta_json) 
                                VALUES (?, ?, ?, ?, ?)
                            """, (
                                message_type,
                                "All Members",  # recipient_name
                                "Broadcast",    # recipient_number
                                "pending",      # status
                                announcement    # Store message in meta_json field
                            ))
                            conn.commit()
                            st.success("✅ Announcement saved and queued for delivery!\n\nn8n will process and send to all members.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error saving announcement: {str(e)}")

        # -----------------------------------------
        # SUBTAB 5: MESSAGE LOG
        # -----------------------------------------
        elif sub_tab == "Message Log":
            st.subheader("📜 Message Delivery Log")
            
            try:
                # Filter options
                col1, col2 = st.columns(2)
                with col1:
                    status_filter = st.selectbox("Filter by Status", 
                                                ["All", "pending", "sent", "failed"])
                with col2:
                    type_filter = st.selectbox("Filter by Type", 
                                              ["All", "birthday", "dashboard", "announcement"])
                
                # Build query
                query = "SELECT * FROM messages_log WHERE 1=1"
                params = []
                
                if status_filter != "All":
                    query += " AND status = ?"
                    params.append(status_filter)
                
                if type_filter != "All":
                    query += " AND message_type = ?"
                    params.append(type_filter)
                
                query += " ORDER BY sent_at DESC LIMIT 100"
                
                messages_df = pd.read_sql_query(query, conn, params=params)
                
                if not messages_df.empty:
                    st.dataframe(messages_df, use_container_width=True, hide_index=True)
                    st.info(f"📊 Showing {len(messages_df)} message(s)")
                    
                    # Export log
                    csv = messages_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Message Log (CSV)",
                        data=csv,
                        file_name=f"message_log_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
                else:
                    st.info("ℹ️ No messages found matching the filters.")
            except Exception as e:
                st.error(f"❌ Error loading message log: {str(e)}")

        conn.close()

    elif password:
        st.error("❌ Incorrect password")
    else:
        st.info("ℹ️ Please enter your admin password to continue.")

# -----------------------------------------
# FOOTER
# -----------------------------------------
st.sidebar.markdown("---")
st.sidebar.info("📍 St. Joseph Parish System v1.0")
st.sidebar.caption(f"🕐 Current Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
