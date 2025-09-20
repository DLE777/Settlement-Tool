from typing import Dict, Any, List
from datetime import datetime

def validate_settlement_inputs(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate all settlement calculator inputs
    Returns a dictionary with validation results and error messages
    """
    validation_result = {
        'valid': True,
        'errors': [],
        'warnings': []
    }
    
    errors = validation_result['errors']
    warnings = validation_result['warnings']
    
    # Case information validation
    _validate_case_information(inputs, errors, warnings)
    
    # Settlement scenarios validation
    _validate_settlement_scenarios(inputs, errors, warnings)
    
    # Litigation parameters validation
    _validate_litigation_parameters(inputs, errors, warnings)
    
    # Financial validation
    _validate_financial_parameters(inputs, errors, warnings)
    
    # Consistency checks
    _validate_consistency(inputs, errors, warnings)
    
    # Set overall validation status
    validation_result['valid'] = len(errors) == 0
    
    return validation_result

def _validate_case_information(inputs: Dict[str, Any], errors: List[str], warnings: List[str]) -> None:
    """Validate basic case information"""
    
    case_name = inputs.get('case_name', '')
    discount_rate = inputs.get('discount_rate', 8.0)
    mediation_date = inputs.get('mediation_date')
    
    if not case_name or len(case_name.strip()) == 0:
        warnings.append("Consider adding a case name for better record keeping")
    
    if discount_rate < 0 or discount_rate > 25:
        errors.append("Discount rate must be between 0% and 25%")
    elif discount_rate > 15:
        warnings.append("Discount rate above 15% is unusually high")
    
    if mediation_date and mediation_date < datetime.now().date():
        warnings.append("Mediation date is in the past")

def _validate_settlement_scenarios(inputs: Dict[str, Any], errors: List[str], warnings: List[str]) -> None:
    """Validate settlement scenario inputs"""
    
    settlement_a = inputs.get('settlement_amount_a', 0)
    settlement_b = inputs.get('settlement_amount_b', 0)
    
    # At least one scenario should have an amount
    if settlement_a == 0 and settlement_b == 0:
        errors.append("At least one settlement scenario must have an amount greater than zero")
    
    # Individual scenario validation
    for scenario in ['a', 'b']:
        amount = inputs.get(f'settlement_amount_{scenario}', 0)
        structure = inputs.get(f'payment_structure_{scenario}', 'Lump Sum')
        
        if amount < 0:
            errors.append(f"Settlement amount {scenario.upper()} cannot be negative")
        
        if amount > 0 and amount > 100000000:  # $100M
            warnings.append(f"Settlement amount {scenario.upper()} is extremely large")
        
        if structure != 'Lump Sum':
            payment_date = inputs.get(f'first_payment_date_{scenario}')
            if payment_date and payment_date < datetime.now().date():
                warnings.append(f"First payment date for scenario {scenario.upper()} is in the past")

def _validate_litigation_parameters(inputs: Dict[str, Any], errors: List[str], warnings: List[str]) -> None:
    """Validate litigation alternative parameters"""
    
    probability = inputs.get('probability_success', 50)
    estimated_award = inputs.get('estimated_award', 0)
    your_fees = inputs.get('your_attorney_fees', 0)
    other_fees = inputs.get('other_party_fees', 0)
    time_months = inputs.get('time_to_resolution_months', 12)
    
    # Probability validation
    if probability < 0 or probability > 100:
        errors.append("Probability of success must be between 0% and 100%")
    elif probability < 10:
        warnings.append("Very low probability of litigation success - strongly consider settlement")
    elif probability > 90:
        warnings.append("Very high probability claimed - ensure realistic assessment")
    
    # Award validation
    if estimated_award < 0:
        errors.append("Estimated award cannot be negative")
    elif estimated_award == 0:
        warnings.append("Zero estimated award makes litigation unlikely to be viable")
    
    # Attorney fees validation
    if your_fees < 0:
        errors.append("Attorney fees cannot be negative")
    elif your_fees > estimated_award * 0.5 and estimated_award > 0:
        warnings.append("Attorney fees exceed 50% of potential award")
    
    if other_fees < 0:
        errors.append("Other party fees cannot be negative")
    
    # Time validation
    if time_months < 1:
        errors.append("Time to resolution must be at least 1 month")
    elif time_months > 60:
        warnings.append("Time to resolution over 5 years is extremely long")
    elif time_months > 24:
        warnings.append("Extended litigation timeline increases costs and uncertainty")

def _validate_financial_parameters(inputs: Dict[str, Any], errors: List[str], warnings: List[str]) -> None:
    """Validate financial parameters and costs"""
    
    # Settlement costs validation
    attorney_fees_settle = inputs.get('attorney_fees_settle', 0)
    mediator_fees = inputs.get('mediator_fees', 0)
    other_settlement_costs = inputs.get('other_settlement_costs', 0)
    
    costs = [
        ('attorney_fees_settle', attorney_fees_settle, 'Attorney fees for settlement'),
        ('mediator_fees', mediator_fees, 'Mediator fees'),
        ('other_settlement_costs', other_settlement_costs, 'Other settlement costs')
    ]
    
    for field_name, value, display_name in costs:
        if value < 0:
            errors.append(f"{display_name} cannot be negative")
    
    # Target range validation
    min_acceptable = inputs.get('minimum_acceptable', 0)
    max_exposure = inputs.get('maximum_exposure', 0)
    
    if min_acceptable < 0:
        errors.append("Minimum acceptable settlement cannot be negative")
    
    if max_exposure < 0:
        errors.append("Maximum exposure cannot be negative")
    
    if min_acceptable > 0 and max_exposure > 0 and min_acceptable > max_exposure:
        warnings.append("Minimum acceptable settlement exceeds maximum exposure")

def _validate_consistency(inputs: Dict[str, Any], errors: List[str], warnings: List[str]) -> None:
    """Validate consistency across different input values"""
    
    settlement_a = inputs.get('settlement_amount_a', 0)
    settlement_b = inputs.get('settlement_amount_b', 0)
    estimated_award = inputs.get('estimated_award', 0)
    min_acceptable = inputs.get('minimum_acceptable', 0)
    max_exposure = inputs.get('maximum_exposure', 0)
    
    # Settlement amounts vs targets
    if min_acceptable > 0:
        if settlement_a > 0 and settlement_a < min_acceptable:
            warnings.append("Settlement A is below minimum acceptable amount")
        if settlement_b > 0 and settlement_b < min_acceptable:
            warnings.append("Settlement B is below minimum acceptable amount")
    
    if max_exposure > 0:
        if settlement_a > max_exposure:
            warnings.append("Settlement A exceeds maximum exposure")
        if settlement_b > max_exposure:
            warnings.append("Settlement B exceeds maximum exposure")
    
    # Settlement vs litigation comparison
    if estimated_award > 0:
        if settlement_a > 0 and settlement_a > estimated_award * 1.5:
            warnings.append("Settlement A significantly exceeds potential litigation award")
        if settlement_b > 0 and settlement_b > estimated_award * 1.5:
            warnings.append("Settlement B significantly exceeds potential litigation award")
    
    # Cost reasonableness
    attorney_fees_settle = inputs.get('attorney_fees_settle', 0)
    your_attorney_fees = inputs.get('your_attorney_fees', 0)
    
    if attorney_fees_settle > 0 and your_attorney_fees > 0:
        if attorney_fees_settle > your_attorney_fees:
            warnings.append("Settlement attorney fees exceed estimated litigation fees")
    
    # Negotiation consistency
    current_offer = inputs.get('current_offer', 0)
    current_demand = inputs.get('current_demand', 0)
    settlement_target = inputs.get('settlement_target', 0)
    
    if current_offer > 0 and current_demand > 0:
        if current_offer >= current_demand:
            warnings.append("Current offer meets or exceeds demand - settlement should be possible")
        
        if settlement_target > 0:
            if settlement_target < current_offer:
                warnings.append("Settlement target is below current offer")
            if settlement_target > current_demand:
                warnings.append("Settlement target exceeds current demand")
    
    # Risk factor consistency
    business_relationship = inputs.get('business_relationship_value', 'Not Important')
    publicity_concerns = inputs.get('publicity_concerns', 'Low Risk')
    
    if business_relationship == 'Critical to Maintain' and publicity_concerns == 'High Risk':
        warnings.append("High relationship value and publicity risk strongly favor settlement")

def validate_negotiation_inputs(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Specific validation for negotiation tracking inputs
    """
    validation_result = {
        'valid': True,
        'errors': [],
        'warnings': []
    }
    
    current_offer = inputs.get('current_offer', 0)
    current_demand = inputs.get('current_demand', 0)
    settlement_target = inputs.get('settlement_target', 0)
    
    if current_offer < 0:
        validation_result['errors'].append("Current offer cannot be negative")
    
    if current_demand < 0:
        validation_result['errors'].append("Current demand cannot be negative")
    
    if settlement_target < 0:
        validation_result['errors'].append("Settlement target cannot be negative")
    
    if current_offer > 0 and current_demand > 0 and current_offer > current_demand:
        validation_result['warnings'].append("Offer exceeds demand - unusual negotiation position")
    
    validation_result['valid'] = len(validation_result['errors']) == 0
    
    return validation_result