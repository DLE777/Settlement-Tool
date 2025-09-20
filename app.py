import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import json
import os
from calculator import SettlementComparisonCalculator
from validators import validate_settlement_inputs

# Configure page
st.set_page_config(
    page_title="Settlement Comparison Calculator",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize calculator
if 'calculator' not in st.session_state:
    st.session_state.calculator = SettlementComparisonCalculator()

# Clean up any stale reset flags
for key in ["show_reset_confirm", "perform_reset"]:
    st.session_state.pop(key, None)

def format_currency(amount):
    """
    Format currency amounts with proper formatting.
    Returns properly formatted currency strings like "$123,456.78" 
    and negative values as "-$123.45" format.
    """
    if amount < 0:
        return f"-${abs(amount):,.2f}"
    else:
        return f"${amount:,.2f}"

def save_user_data():
    """Save current session state to a JSON file with change detection"""
    try:
        # Get all relevant data from session state
        data_to_save = {}
        exclude_keys = ['calculator', 'calculation_results', 'settlement_inputs', 'show_clear_success', 'show_reset_confirm', 'perform_reset', 'data_loaded', '_last_save_hash']
        
        for key, value in st.session_state.items():
            if key not in exclude_keys:
                # Convert date objects to strings for JSON serialization
                if isinstance(value, date):
                    data_to_save[key] = value.isoformat()
                elif isinstance(value, datetime):
                    data_to_save[key] = value.isoformat()
                else:
                    data_to_save[key] = value
        
        # Check if data has changed since last save (optimize redundant saves)
        import json as json_lib
        import hashlib
        current_data_str = json_lib.dumps(data_to_save, sort_keys=True)
        current_data_hash = hashlib.md5(current_data_str.encode()).hexdigest()
        last_save_hash = st.session_state.get('_last_save_hash', None)
        
        if current_data_hash == last_save_hash:
            return True  # No changes, skip save
        
        # Save to backups directory
        backup_file = get_backup_filename()
        os.makedirs(os.path.dirname(backup_file), exist_ok=True)
        with open(backup_file, 'w') as f:
            json.dump(data_to_save, f, indent=2, default=str)
        
        # Remember this save hash and last case
        st.session_state['_last_save_hash'] = current_data_hash
        case_name = st.session_state.get('case_name', '').strip() or st.session_state.get('_save_name', 'default')
        save_last_case(case_name)
        
        return True
    except Exception as e:
        st.error(f"Error saving data: {str(e)}")
        return False

def get_backup_filename(save_name=None):
    """Generate backup filename based on case name or user-provided save name"""
    if not save_name:
        # Try to get case name, or use default
        save_name = st.session_state.get('case_name', '').strip()
        if not save_name:
            save_name = st.session_state.get('_save_name', 'default')
    
    # Sanitize filename - remove unsafe characters
    import re
    safe_name = re.sub(r'[^\w\-_\.]', '_', save_name)
    safe_name = safe_name[:50]  # Limit length
    if not safe_name:
        safe_name = 'default'
    
    return f'backups/settlement_backup_{safe_name}.json'

def save_last_case(case_name):
    """Remember the last case name for auto-restore"""
    try:
        os.makedirs('backups', exist_ok=True)
        with open('backups/.last_case', 'w') as f:
            f.write(case_name)
    except:
        pass  # Fail silently if we can't save

def get_last_case():
    """Get the last case name used"""
    try:
        if os.path.exists('backups/.last_case'):
            with open('backups/.last_case', 'r') as f:
                return f.read().strip()
    except:
        pass
    return 'default'

def get_available_backups():
    """Get list of available backup files"""
    import glob
    backup_files = glob.glob('backups/settlement_backup_*.json')
    backups = []
    for file in backup_files:
        # Extract save name from filename (strip backups/ prefix for display)
        name = file.replace('backups/settlement_backup_', '').replace('.json', '').replace('_', ' ')
        backups.append({'file': file, 'name': name})
    return backups

def load_user_data():
    """Load data from JSON file back to session state"""
    try:
        backup_file = get_backup_filename()
        if os.path.exists(backup_file):
            with open(backup_file, 'r') as f:
                data = json.load(f)
            
            # Restore data to session state
            for key, value in data.items():
                # Convert date strings back to date objects
                if key in ['mediation_date', 'first_payment_date_a', 'first_payment_date_b']:
                    if isinstance(value, str):
                        try:
                            st.session_state[key] = datetime.fromisoformat(value).date()
                        except:
                            st.session_state[key] = value
                    else:
                        st.session_state[key] = value
                # Fix negotiation history timestamp conversion
                elif key == 'negotiation_history' and isinstance(value, list):
                    restored_history = []
                    for round_data in value:
                        if isinstance(round_data, dict) and 'timestamp' in round_data:
                            # Convert timestamp string back to datetime
                            if isinstance(round_data['timestamp'], str):
                                try:
                                    round_data['timestamp'] = datetime.fromisoformat(round_data['timestamp'])
                                except:
                                    round_data['timestamp'] = datetime.now()
                        restored_history.append(round_data)
                    st.session_state[key] = restored_history
                else:
                    st.session_state[key] = value
            
            return True
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return False

def clear_user_data():
    """Clear all user data from session state and backup file"""
    try:
        # Remove session-specific backup file first
        backup_file = get_backup_filename()
        if os.path.exists(backup_file):
            os.remove(backup_file)
        
        # Clear last-case pointer to avoid auto-loading cleared case
        if os.path.exists('backups/.last_case'):
            os.remove('backups/.last_case')
        
        # Reset all form fields to default values (don't just delete keys)
        # Case information defaults
        st.session_state['case_name'] = ''
        st.session_state['mediation_date'] = datetime.now().date()
        st.session_state['dispute_type'] = 'Contract Dispute'
        st.session_state['discount_rate'] = 8.0
        st.session_state['minimum_acceptable'] = 0.0
        st.session_state['maximum_exposure'] = 0.0
        st.session_state['attorney_fees_settle'] = 0.0
        st.session_state['mediator_fees'] = 0.0
        st.session_state['other_settlement_costs'] = 0.0
        
        # Settlement scenarios defaults
        st.session_state['settlement_amount_a'] = 0.0
        st.session_state['settlement_amount_b'] = 0.0
        st.session_state['payment_structure_a'] = 'Lump Sum'
        st.session_state['payment_structure_b'] = 'Lump Sum'
        st.session_state['first_payment_date_a'] = datetime.now().date()
        st.session_state['first_payment_date_b'] = datetime.now().date()
        st.session_state['notes_a'] = ''
        st.session_state['notes_b'] = ''
        
        # Litigation alternative defaults
        st.session_state['probability_success'] = 50
        st.session_state['estimated_award'] = 0.0
        st.session_state['time_to_resolution_months'] = 12
        st.session_state['your_attorney_fees'] = 0.0
        st.session_state['other_party_fees'] = 0.0
        st.session_state['business_relationship_value'] = 'Not Important'
        st.session_state['publicity_concerns'] = 'Low Risk'
        st.session_state['enforcement_difficulty'] = 'Easy to Enforce'
        
        # Negotiation tracking defaults
        st.session_state['current_offer'] = 0.0
        st.session_state['current_demand'] = 0.0
        st.session_state['settlement_target'] = 0.0
        st.session_state['negotiation_history'] = []
        
        # Clear other temporary states
        for key in ['calculation_results', 'settlement_inputs', 'show_clear_success', 'show_reset_confirm', 'perform_reset']:
            st.session_state.pop(key, None)
            
        return True
    except Exception as e:
        st.error(f"Error clearing data: {str(e)}")
        return False

def main():
    # Auto-load saved data on startup (only once per session)
    if 'data_loaded' not in st.session_state:
        st.session_state.data_loaded = True
        # Try to restore the last case used
        last_case = get_last_case()
        backup_file = get_backup_filename(last_case)
        if os.path.exists(backup_file):
            # Temporarily override for loading the last case
            original_get_backup = get_backup_filename
            def temp_get_backup_startup():
                return backup_file
            globals()['get_backup_filename'] = temp_get_backup_startup
            load_user_data()
            # Restore original function
            globals()['get_backup_filename'] = original_get_backup
        else:
            load_user_data()  # Fall back to default behavior
    
    st.title("⚖️ Settlement Comparison Calculator")
    st.markdown("**Professional mediation tool for comparing settlement paths vs litigation**")
    
    # Sidebar for data management
    with st.sidebar:
        st.header("💾 Data Management")
        
        # Save name input
        save_name = st.text_input("Save Name", 
            value=st.session_state.get('case_name', ''),
            placeholder="Enter name for this case",
            help="Name for saving/loading this case data",
            key="_save_name")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Data", help="Backup current data"):
                if save_user_data():
                    st.success(f"Data saved as '{save_name or 'default'}'!")
                    
        with col2:
            # Show available backups for loading
            available_backups = get_available_backups()
            if available_backups:
                backup_names = [backup['name'] for backup in available_backups]
                selected_backup = st.selectbox("📂 Load From:", 
                    options=backup_names, 
                    index=0 if backup_names else None,
                    help="Select backup to load")
                if st.button("Load", help="Restore selected backup"):
                    # Find the selected backup file
                    selected_file = None
                    for backup in available_backups:
                        if backup['name'] == selected_backup:
                            selected_file = backup['file']
                            break
                    if selected_file and os.path.exists(selected_file):
                        # Temporarily override the filename for loading
                        original_get_backup = get_backup_filename
                        def temp_get_backup():
                            return selected_file
                        globals()['get_backup_filename'] = temp_get_backup
                        if load_user_data():
                            st.success(f"Data loaded from '{selected_backup}'!")
                            st.rerun()
                        # Restore original function
                        globals()['get_backup_filename'] = original_get_backup
            else:
                st.info("No saved backups found")
        
        if st.button("🗑️ Clear All Data", help="Remove all data and start fresh"):
            if clear_user_data():
                st.success("All data cleared!")
                st.rerun()
        
        st.divider()
        
        # Show current backup status
        current_backup = get_backup_filename()
        if os.path.exists(current_backup):
            backup_name = current_backup.replace('settlement_backup_', '').replace('.json', '').replace('_', ' ')
            st.info(f"💾 Current backup: '{backup_name}'")
        else:
            st.info("ℹ️ No backup for current case")
        
        # Show all available backups
        all_backups = get_available_backups()
        if all_backups:
            st.write(f"📁 **Available backups:** {len(all_backups)}")
            for backup in all_backups[:3]:  # Show first 3
                st.write(f"• {backup['name']}")
            if len(all_backups) > 3:
                st.write(f"• ... and {len(all_backups) - 3} more")
        
        # Auto-save on any input change
        if st.button("🔄 Auto-Save Now", help="Save current session immediately"):
            if save_user_data():
                st.success("Auto-saved!")
    
    # Create tabs for different sections
    tabs = st.tabs(["📋 Case Information", "💰 Settlement Scenarios", "⚖️ Litigation Alternative", "📊 Analysis & Comparison", "📈 Negotiation Tracking"])
    
    with tabs[0]:
        render_case_information()
        # Auto-save after case information changes
        save_user_data()
    
    with tabs[1]:
        render_settlement_scenarios()
        # Auto-save after settlement scenarios changes
        save_user_data()
    
    with tabs[2]:
        render_litigation_alternative()
        # Auto-save after litigation alternative changes  
        save_user_data()
    
    with tabs[3]:
        render_analysis_comparison()
        # Auto-save after analysis changes
        save_user_data()
    
    with tabs[4]:
        render_negotiation_tracking()
        # Auto-save after negotiation tracking changes
        save_user_data()

def render_case_information():
    st.header("Case Information & Parameters")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Basic Case Information")
        
        case_name = st.text_input("Case Name/Description", 
            placeholder="Enter case description", key="case_name")
        
        mediation_date = st.date_input("Mediation Date", 
            value=datetime.now().date(), key="mediation_date")
        
        dispute_type = st.selectbox("Dispute Type",
            ["Contract Dispute", "Payment Dispute", "Partnership Issue", "Employment Matter", "Other"],
            key="dispute_type")
        
        st.subheader("💼 Financial Parameters")
        
        discount_rate = st.slider("Discount Rate (%)", 
            min_value=0.0, max_value=20.0, value=8.0, step=0.5,
            help="Annual discount rate for present value calculations",
            key="discount_rate")
        
    with col2:
        st.subheader("🎯 Settlement Target Range")
        
        st.markdown("*Optional guidance fields for negotiation strategy*")
        
        minimum_acceptable = st.number_input("Minimum Acceptable Settlement ($)",
            min_value=0.0, value=0.0, step=1000.0,
            help="Lowest amount client would consider",
            key="minimum_acceptable")
        
        maximum_exposure = st.number_input("Maximum Potential Liability ($)",
            min_value=0.0, value=0.0, step=1000.0,
            help="Highest potential liability exposure",
            key="maximum_exposure")
        
        st.subheader("💰 Settlement Costs")
        
        attorney_fees_settle = st.number_input("Attorney Fees to Settle ($)",
            min_value=0.0, value=0.0, step=500.0,
            help="Estimated cost to negotiate settlement",
            key="attorney_fees_settle")
        
        mediator_fees = st.number_input("Mediator Fees ($)",
            min_value=0.0, value=0.0, step=500.0,
            key="mediator_fees")
        
        other_settlement_costs = st.number_input("Other Settlement Costs ($)",
            min_value=0.0, value=0.0, step=100.0,
            help="Experts, document review, etc.",
            key="other_settlement_costs")

def render_settlement_scenarios():
    st.header("Settlement Scenarios Comparison")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔵 Settlement Scenario A")
        
        settlement_amount_a = st.number_input("Settlement Amount A ($)",
            min_value=0.0, value=0.0, step=1000.0,
            key="settlement_amount_a")
        
        # Real-time validation warning for large settlement amounts
        if settlement_amount_a > 10000000:  # $10M
            st.warning("Settlement amount is extremely large")
        
        payment_structure_a = st.selectbox("Payment Structure A",
            ["Lump Sum", "2 Payments", "3 Payments", "Quarterly for 1 Year"],
            key="payment_structure_a")
        
        if payment_structure_a != "Lump Sum":
            first_payment_date_a = st.date_input("First Payment Date A",
                value=datetime.now().date(),
                key="first_payment_date_a")
        else:
            st.session_state["first_payment_date_a"] = datetime.now().date()
        
        notes_a = st.text_area("Notes/Terms A",
            placeholder="Special conditions for Scenario A",
            key="notes_a")
    
    with col2:
        st.subheader("🟢 Settlement Scenario B")
        
        settlement_amount_b = st.number_input("Settlement Amount B ($)",
            min_value=0.0, value=0.0, step=1000.0,
            key="settlement_amount_b")
        
        # Real-time validation warning for large settlement amounts
        if settlement_amount_b > 10000000:  # $10M
            st.warning("Settlement amount is extremely large")
        
        payment_structure_b = st.selectbox("Payment Structure B",
            ["Lump Sum", "2 Payments", "3 Payments", "Quarterly for 1 Year"],
            key="payment_structure_b")
        
        if payment_structure_b != "Lump Sum":
            first_payment_date_b = st.date_input("First Payment Date B",
                value=datetime.now().date(),
                key="first_payment_date_b")
        else:
            st.session_state["first_payment_date_b"] = datetime.now().date()
        
        notes_b = st.text_area("Notes/Terms B",
            placeholder="Special conditions for Scenario B",
            key="notes_b")
    
    # Show payment schedules if amounts are entered
    if st.session_state.get("settlement_amount_a", 0) > 0 or st.session_state.get("settlement_amount_b", 0) > 0:
        st.divider()
        st.subheader("📅 Payment Schedules Preview")
        
        col1, col2 = st.columns(2)
        
        if st.session_state.get("settlement_amount_a", 0) > 0:
            with col1:
                st.write("**Scenario A Payment Schedule:**")
                schedule_a = st.session_state.calculator.create_payment_schedule(
                    st.session_state.get("settlement_amount_a", 0),
                    st.session_state.get("payment_structure_a", "Lump Sum"),
                    st.session_state.get("first_payment_date_a", datetime.now().date())
                )
                for i, payment in enumerate(schedule_a, 1):
                    st.write(f"Payment {i}: {format_currency(payment['amount'])} on {payment['date']}")
        
        if st.session_state.get("settlement_amount_b", 0) > 0:
            with col2:
                st.write("**Scenario B Payment Schedule:**")
                schedule_b = st.session_state.calculator.create_payment_schedule(
                    st.session_state.get("settlement_amount_b", 0),
                    st.session_state.get("payment_structure_b", "Lump Sum"),
                    st.session_state.get("first_payment_date_b", datetime.now().date())
                )
                for i, payment in enumerate(schedule_b, 1):
                    st.write(f"Payment {i}: {format_currency(payment['amount'])} on {payment['date']}")

def render_litigation_alternative():
    st.header("Litigation Alternative Analysis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("⚖️ Litigation Outcomes")
        
        probability_success = st.slider("Probability of Favorable Outcome (%)",
            min_value=0, max_value=100, value=50, step=5,
            help="Your estimated chance of winning at trial",
            key="probability_success")
        
        # Real-time validation warning for high probability
        if probability_success > 90:
            st.warning("Success probability >90% may be optimistic")
        
        estimated_award = st.number_input("Estimated Award if Successful ($)",
            min_value=0.0, value=0.0, step=5000.0,
            help="Expected monetary award if you win",
            key="estimated_award")
        
        time_to_resolution_months = st.number_input("Estimated Time to Resolution (months)",
            min_value=1, max_value=60, value=12, step=1,
            help="Time from now until trial verdict",
            key="time_to_resolution_months")
        
        # Real-time validation warning for extended timeline
        if time_to_resolution_months > 24:
            st.warning("Extended timeline increases uncertainty")
    
    with col2:
        st.subheader("💸 Litigation Costs")
        
        your_attorney_fees = st.number_input("Your Attorney Fees ($)",
            min_value=0.0, value=0.0, step=2500.0,
            help="Total estimated cost to take case to trial",
            key="your_attorney_fees")
        
        # Real-time validation warning for high attorney fees
        estimated_award = st.session_state.get('estimated_award', 0)
        if your_attorney_fees > 0 and estimated_award > 0 and your_attorney_fees > estimated_award * 0.5:
            st.warning("Attorney fees exceed 50% of potential award")
        
        other_party_fees = st.number_input("Other Party's Likely Fees ($)",
            min_value=0.0, value=0.0, step=2500.0,
            help="For fee-shifting analysis if applicable",
            key="other_party_fees")
        
        st.subheader("🔍 Additional Risk Factors")
        
        business_relationship_value = st.selectbox("Business Relationship Value",
            ["Critical to Maintain", "Somewhat Important", "Not Important"],
            help="Importance of preserving relationship with other party",
            key="business_relationship_value")
        
        publicity_concerns = st.selectbox("Publicity Concerns",
            ["High Risk", "Medium Risk", "Low Risk"],
            help="Risk of negative publicity from litigation",
            key="publicity_concerns")
        
        enforcement_difficulty = st.selectbox("Enforcement Difficulty",
            ["Easy to Enforce", "Moderate Risk", "High Risk"],
            help="Difficulty of collecting judgment if you win",
            key="enforcement_difficulty")

def render_analysis_comparison():
    st.header("Settlement Analysis & Comparison")
    
    # Get all input values from session state
    inputs = get_all_inputs()
    
    # Validate inputs
    validation_result = validate_settlement_inputs(inputs)
    
    if validation_result['valid']:
        # Calculate settlement comparison
        results = st.session_state.calculator.calculate_settlement_comparison(inputs)
        
        # Store results for other tabs
        st.session_state.calculation_results = results
        st.session_state.settlement_inputs = inputs
        
        # Present Value Analysis
        st.subheader("💰 Present Value Analysis")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Settlement A (Net PV)", 
                format_currency(results['scenario_a']['net_present_value']),
                help="Present value after settlement costs")
            
            with st.expander("Scenario A Details"):
                st.write(f"**Gross Present Value:** {format_currency(results['scenario_a']['gross_present_value'])}")
                st.write(f"**Settlement Costs:** {format_currency(results['scenario_a']['settlement_costs'])}")
                st.write(f"**Payment Structure:** {results['scenario_a']['payment_structure']}")
        
        with col2:
            st.metric("Settlement B (Net PV)", 
                format_currency(results['scenario_b']['net_present_value']),
                help="Present value after settlement costs")
            
            with st.expander("Scenario B Details"):
                st.write(f"**Gross Present Value:** {format_currency(results['scenario_b']['gross_present_value'])}")
                st.write(f"**Settlement Costs:** {format_currency(results['scenario_b']['settlement_costs'])}")
                st.write(f"**Payment Structure:** {results['scenario_b']['payment_structure']}")
        
        with col3:
            st.metric("Litigation (Expected Value)", 
                format_currency(results['litigation']['net_expected_value']),
                help="Expected value accounting for probability and costs")
            
            with st.expander("Litigation Details"):
                st.write(f"**Success Probability:** {results['litigation']['probability_success']:.0f}%")
                st.write(f"**Expected Award:** {format_currency(results['litigation']['expected_award'])}")
                st.write(f"**Discounted Award:** {format_currency(results['litigation']['discounted_award'])}")
                st.write(f"**Total Litigation Costs:** {format_currency(results['litigation']['total_litigation_costs'])}")
        
        st.divider()
        
        # Comparison Analysis
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Financial Comparison")
            
            comparison = results['comparison']
            
            st.success(f"**Best Financial Option:** {comparison['best_financial_option']}")
            st.write(f"**Net Present Value:** {format_currency(comparison['best_value'])}")
            
            # Comparison chart
            scenarios_df = pd.DataFrame([
                {"Option": "Settlement A", "Net Present Value": results['scenario_a']['net_present_value']},
                {"Option": "Settlement B", "Net Present Value": results['scenario_b']['net_present_value']},
                {"Option": "Litigation", "Net Present Value": results['litigation']['net_expected_value']}
            ])
            
            fig = px.bar(scenarios_df, x='Option', y='Net Present Value',
                        title="Settlement Options Comparison",
                        text='Net Present Value',
                        color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'])
            fig.update_layout(
                showlegend=False,
                height=500,
                yaxis_tickformat='$,.0f',
                yaxis_showgrid=True,
                yaxis_gridcolor='lightgray',
                font_size=14
            )
            fig.update_traces(texttemplate='$%{text:,.0f}', textposition='outside')
            st.plotly_chart(fig, width='stretch')
        
        with col2:
            st.subheader("⚠️ Risk Assessment")
            
            risk = results['risk_analysis']
            
            # Risk level with color coding
            risk_level = risk['risk_level']
            if 'High' in risk_level:
                st.error(f"**Risk Level:** {risk_level}")
            elif 'Medium' in risk_level:
                st.warning(f"**Risk Level:** {risk_level}")
            else:
                st.info(f"**Risk Level:** {risk_level}")
            
            st.write(f"**Total Risk Score:** {risk['total_risk_score']}/12")
            
            # Risk factors breakdown
            st.write("**Risk Factors:**")
            for factor, data in risk['risk_factors'].items():
                if factor == 'litigation_uncertainty':
                    st.write(f"• Litigation Uncertainty: {data['probability']}% success (Score: {data['risk_score']})")
                else:
                    st.write(f"• {factor.replace('_', ' ').title()}: {data['value']} (Score: {data['risk_score']})")
        
        # Recommendations
        st.subheader("💡 Strategic Recommendations")
        recommendations = st.session_state.calculator.generate_recommendations(inputs, results)
        
        for i, rec in enumerate(recommendations, 1):
            st.write(f"{i}. {rec}")
        
        # Display warnings if any
        if validation_result.get('warnings'):
            st.warning("Analysis Warnings:")
            for warning in validation_result['warnings']:
                st.warning(f"• {warning}")
    
    else:
        st.error("Input Validation Errors:")
        for error in validation_result['errors']:
            st.error(f"• {error}")
        
        # Display warnings even when there are errors
        if validation_result.get('warnings'):
            st.warning("Input Warnings:")
            for warning in validation_result['warnings']:
                st.warning(f"• {warning}")

def render_negotiation_tracking():
    st.header("Negotiation Tracking")
    
    # Initialize negotiation history in session state
    if 'negotiation_history' not in st.session_state:
        st.session_state.negotiation_history = []
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🤝 Current Negotiation Status")
        
        current_offer = st.number_input("Current Offer from Other Party ($)",
            min_value=0.0, value=0.0, step=1000.0,
            help="Latest offer received",
            key="current_offer")
        
        current_demand = st.number_input("Your Current Demand ($)",
            min_value=0.0, value=0.0, step=1000.0,
            help="Your latest demand",
            key="current_demand")
        
        settlement_target = st.number_input("Your Settlement Target ($)",
            min_value=0.0, value=0.0, step=1000.0,
            help="Your ideal settlement amount",
            key="settlement_target")
        
        # Add Round button
        st.divider()
        if st.button("📝 Add Round", help="Save current offer/demand to negotiation history"):
            if current_offer > 0 or current_demand > 0:
                # Calculate metrics directly instead of using get_all_inputs()
                midpoint = (current_offer + current_demand) / 2 if current_demand > 0 else current_offer
                gap = abs(current_demand - current_offer) if current_demand > current_offer else 0
                gap_percentage = (gap / current_demand * 100) if current_demand > 0 else 0
                
                round_data = {
                    'round_number': len(st.session_state.negotiation_history) + 1,
                    'timestamp': datetime.now(),
                    'current_offer': current_offer,
                    'current_demand': current_demand,
                    'midpoint': midpoint,
                    'gap': gap,
                    'gap_percentage': gap_percentage,
                    'settlement_target': settlement_target
                }
                
                st.session_state.negotiation_history.append(round_data)
                st.success(f"Round {round_data['round_number']} added to negotiation history!")
                st.rerun()
            else:
                st.error("Please enter at least one value (offer or demand) before adding a round")
    
    with col2:
        st.subheader("📈 Negotiation Metrics")
        
        if current_offer > 0 or current_demand > 0:
            inputs = get_all_inputs()
            negotiation = st.session_state.calculator.calculate_negotiation_metrics(inputs)
            
            if negotiation['midpoint'] > 0:
                st.metric("Midpoint", format_currency(negotiation['midpoint']))
                st.metric("Current Gap", format_currency(negotiation['gap']))
                st.metric("Gap Percentage", f"{negotiation['gap_percentage']:.1f}%")
                
                if settlement_target > 0:
                    st.divider()
                    st.write("**Movement Needed:**")
                    st.write(f"From Offer: {format_currency(negotiation['movement_needed_from_offer'])}")
                    st.write(f"From Demand: {format_currency(negotiation['movement_needed_from_demand'])}")
            else:
                st.info("Enter offer and demand amounts to see negotiation metrics")
        else:
            st.info("Enter current offer and demand to track negotiation progress")
    
    # Display negotiation history
    if st.session_state.negotiation_history:
        st.divider()
        st.subheader("📜 Negotiation History")
        
        # Create history table
        history_data = []
        for round_data in st.session_state.negotiation_history:
            history_data.append({
                'Round #': round_data['round_number'],
                'Date/Time': round_data['timestamp'].strftime('%Y-%m-%d %H:%M'),
                'Offer': format_currency(round_data['current_offer']),
                'Demand': format_currency(round_data['current_demand']),
                'Midpoint': format_currency(round_data['midpoint']),
                'Gap': format_currency(round_data['gap'])
            })
        
        history_df = pd.DataFrame(history_data)
        st.dataframe(history_df, use_container_width=True)
        
        # Movement analysis chart (only show if 2+ rounds)
        if len(st.session_state.negotiation_history) >= 2:
            st.divider()
            st.subheader("📊 Movement Analysis - Convergence Trend")
            
            # Prepare data for chart
            chart_data = []
            for round_data in st.session_state.negotiation_history:
                chart_data.append({
                    'Round': round_data['round_number'],
                    'Offer': round_data['current_offer'],
                    'Demand': round_data['current_demand'],
                    'Midpoint': round_data['midpoint'],
                    'Gap': round_data['gap']
                })
            
            chart_df = pd.DataFrame(chart_data)
            
            # Create convergence chart
            fig = go.Figure()
            
            # Add offer line
            fig.add_trace(go.Scatter(
                x=chart_df['Round'], 
                y=chart_df['Offer'],
                mode='lines+markers',
                name='Offer',
                line=dict(color='green', width=3),
                marker=dict(size=8)
            ))
            
            # Add demand line
            fig.add_trace(go.Scatter(
                x=chart_df['Round'], 
                y=chart_df['Demand'],
                mode='lines+markers',
                name='Demand',
                line=dict(color='red', width=3),
                marker=dict(size=8)
            ))
            
            # Add midpoint line
            fig.add_trace(go.Scatter(
                x=chart_df['Round'], 
                y=chart_df['Midpoint'],
                mode='lines+markers',
                name='Midpoint',
                line=dict(color='blue', width=2, dash='dash'),
                marker=dict(size=6)
            ))
            
            fig.update_layout(
                title='Negotiation Convergence Over Time',
                xaxis_title='Round Number',
                yaxis_title='Amount ($)',
                yaxis_tickformat='$,.0f',
                hovermode='x unified',
                showlegend=True
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Gap reduction analysis
            col1, col2 = st.columns(2)
            with col1:
                first_gap = st.session_state.negotiation_history[0]['gap']
                last_gap = st.session_state.negotiation_history[-1]['gap']
                gap_reduction = first_gap - last_gap
                gap_reduction_pct = (gap_reduction / first_gap * 100) if first_gap > 0 else 0
                
                st.metric("Gap Reduction", 
                         format_currency(gap_reduction),
                         f"{gap_reduction_pct:.1f}% decrease")
            
            with col2:
                avg_offer_movement = 0
                avg_demand_movement = 0
                
                if len(st.session_state.negotiation_history) > 1:
                    offer_movements = []
                    demand_movements = []
                    
                    for i in range(1, len(st.session_state.negotiation_history)):
                        prev_round = st.session_state.negotiation_history[i-1]
                        curr_round = st.session_state.negotiation_history[i]
                        
                        offer_movements.append(curr_round['current_offer'] - prev_round['current_offer'])
                        demand_movements.append(prev_round['current_demand'] - curr_round['current_demand'])
                    
                    avg_offer_movement = sum(offer_movements) / len(offer_movements)
                    avg_demand_movement = sum(demand_movements) / len(demand_movements)
                
                st.metric("Avg. Offer Increase", format_currency(avg_offer_movement))
                st.metric("Avg. Demand Decrease", format_currency(avg_demand_movement))
        
        # Clear history button
        if st.button("🗑️ Clear History", help="Remove all negotiation rounds"):
            st.session_state.negotiation_history = []
            st.session_state.show_clear_success = True
            st.rerun()
    
    # Show clear success message if flag is set
    if st.session_state.get('show_clear_success', False):
        st.success("Negotiation history cleared!")
        st.session_state.show_clear_success = False
    
    # Export functionality
    st.divider()
    st.subheader("📤 Export Analysis")
    
    if 'calculation_results' in st.session_state:
        if st.button("Generate Settlement Analysis Report"):
            # Create comprehensive report data
            results = st.session_state.calculation_results
            inputs = st.session_state.settlement_inputs
            
            report_data = {
                'Case Information': {
                    'Case Name': inputs.get('case_name', 'Not Specified'),
                    'Mediation Date': str(inputs.get('mediation_date', 'Not Specified')),
                    'Dispute Type': inputs.get('dispute_type', 'Not Specified'),
                    'Discount Rate': f"{inputs.get('discount_rate', 8)}%"
                },
                'Settlement Analysis': {
                    'Scenario A Net PV': results['scenario_a']['net_present_value'],
                    'Scenario B Net PV': results['scenario_b']['net_present_value'],
                    'Litigation Expected Value': results['litigation']['net_expected_value'],
                    'Best Financial Option': results['comparison']['best_financial_option'],
                    'Risk Level': results['risk_analysis']['risk_level']
                },
                'Recommendations': st.session_state.calculator.generate_recommendations(inputs, results),
                'Negotiation History': st.session_state.negotiation_history if st.session_state.negotiation_history else []
            }
            
            # Convert to JSON for download
            import json
            report_json = json.dumps(report_data, indent=2, default=str)
            
            st.download_button(
                label="Download Analysis Report (JSON)",
                data=report_json,
                file_name=f"settlement_analysis_{inputs.get('case_name', 'case').replace(' ', '_')}.json",
                mime="application/json"
            )
    else:
        st.info("📋 **To generate a full analysis report:**")
        st.write("1. Complete the Case Information tab")
        st.write("2. Add Settlement Scenarios")
        st.write("3. Add Litigation Alternative details")
        st.write("4. Go to 'Analysis & Comparison' tab to run calculations")
        st.write("5. Return here to download the complete report")
        
        # Offer negotiation-only export
        if st.session_state.negotiation_history:
            st.divider()
            if st.button("Download Negotiation History Only"):
                import json
                negotiation_data = {
                    'Case Name': st.session_state.get('case_name', 'Not Specified'),
                    'Export Date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                    'Negotiation History': st.session_state.negotiation_history
                }
                
                negotiation_json = json.dumps(negotiation_data, indent=2, default=str)
                
                st.download_button(
                    label="Download Negotiation History (JSON)",
                    data=negotiation_json,
                    file_name=f"negotiation_history_{st.session_state.get('case_name', 'case').replace(' ', '_')}.json",
                    mime="application/json"
                )

def get_all_inputs():
    """Collect all input values from session state"""
    inputs = {}
    
    # Get all values from session state
    for key in st.session_state:
        if not key.startswith('calculator') and not key.startswith('calculation_results'):
            inputs[key] = st.session_state[key]
    
    return inputs

if __name__ == "__main__":
    main()