import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

class SettlementComparisonCalculator:
    """
    Core calculator class for settlement comparison and analysis
    """
    
    def __init__(self):
        self.default_discount_rate = 8.0  # Default 8% annual discount rate
    
    def calculate_settlement_comparison(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main calculation method that compares settlement scenarios vs litigation
        """
        results = {}
        
        # Calculate present values for each scenario
        results['scenario_a'] = self.calculate_scenario_present_value(inputs, 'A')
        results['scenario_b'] = self.calculate_scenario_present_value(inputs, 'B')
        results['litigation'] = self.calculate_litigation_expected_value(inputs)
        
        # Compare scenarios
        results['comparison'] = self.compare_scenarios(results)
        
        # Risk analysis
        results['risk_analysis'] = self.perform_risk_analysis(inputs, results)
        
        # Negotiation analysis
        results['negotiation'] = self.calculate_negotiation_metrics(inputs)
        
        return results
    
    def calculate_scenario_present_value(self, inputs: Dict[str, Any], scenario: str) -> Dict[str, Any]:
        """
        Calculate present value for a settlement scenario (A or B)
        """
        settlement_amount = inputs.get(f'settlement_amount_{scenario.lower()}', 0)
        payment_structure = inputs.get(f'payment_structure_{scenario.lower()}', 'Lump Sum')
        first_payment_date = inputs.get(f'first_payment_date_{scenario.lower()}', datetime.now().date())
        discount_rate = inputs.get('discount_rate', self.default_discount_rate) / 100
        
        # Calculate settlement costs
        attorney_fees_settle = inputs.get('attorney_fees_settle', 0)
        mediator_fees = inputs.get('mediator_fees', 0)
        other_settlement_costs = inputs.get('other_settlement_costs', 0)
        
        total_settlement_costs = attorney_fees_settle + mediator_fees + other_settlement_costs
        
        # Calculate payment schedule
        payment_schedule = self.create_payment_schedule(
            settlement_amount, payment_structure, first_payment_date
        )
        
        # Calculate present value of payments
        present_value = self.calculate_present_value(payment_schedule, discount_rate)
        
        # Net present value after costs
        net_present_value = present_value - total_settlement_costs
        
        return {
            'settlement_amount': settlement_amount,
            'payment_structure': payment_structure,
            'payment_schedule': payment_schedule,
            'gross_present_value': present_value,
            'settlement_costs': total_settlement_costs,
            'net_present_value': net_present_value,
            'cost_breakdown': {
                'attorney_fees': attorney_fees_settle,
                'mediator_fees': mediator_fees,
                'other_costs': other_settlement_costs
            }
        }
    
    def calculate_litigation_expected_value(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate expected value of litigation alternative
        """
        probability_success = inputs.get('probability_success', 50) / 100
        estimated_award = inputs.get('estimated_award', 0)
        your_attorney_fees = inputs.get('your_attorney_fees', 0)
        other_party_fees = inputs.get('other_party_fees', 0)
        time_to_resolution = inputs.get('time_to_resolution_months', 12)
        discount_rate = inputs.get('discount_rate', self.default_discount_rate) / 100
        
        # Expected award value
        expected_award = probability_success * estimated_award
        
        # Discount award for time to resolution
        discount_factor = (1 + discount_rate) ** (time_to_resolution / 12)
        discounted_award = expected_award / discount_factor
        
        # Total litigation costs
        total_litigation_costs = your_attorney_fees + other_party_fees
        
        # Net expected value
        net_expected_value = discounted_award - total_litigation_costs
        
        return {
            'probability_success': probability_success * 100,
            'estimated_award': estimated_award,
            'expected_award': expected_award,
            'discounted_award': discounted_award,
            'time_to_resolution_months': time_to_resolution,
            'your_attorney_fees': your_attorney_fees,
            'other_party_fees': other_party_fees,
            'total_litigation_costs': total_litigation_costs,
            'net_expected_value': net_expected_value
        }
    
    def create_payment_schedule(self, amount: float, structure: str, first_date: date) -> List[Dict[str, Any]]:
        """
        Create payment schedule based on structure
        """
        if structure == 'Lump Sum':
            return [{'date': first_date, 'amount': amount}]
        
        elif structure == '2 Payments':
            payment_amount = amount / 2
            return [
                {'date': first_date, 'amount': payment_amount},
                {'date': first_date + relativedelta(months=6), 'amount': payment_amount}
            ]
        
        elif structure == '3 Payments':
            payment_amount = amount / 3
            return [
                {'date': first_date, 'amount': payment_amount},
                {'date': first_date + relativedelta(months=6), 'amount': payment_amount},
                {'date': first_date + relativedelta(months=12), 'amount': payment_amount}
            ]
        
        elif structure == 'Quarterly for 1 Year':
            payment_amount = amount / 4
            return [
                {'date': first_date + relativedelta(months=i*3), 'amount': payment_amount}
                for i in range(4)
            ]
        
        else:
            return [{'date': first_date, 'amount': amount}]
    
    def calculate_present_value(self, payment_schedule: List[Dict[str, Any]], discount_rate: float) -> float:
        """
        Calculate present value of payment schedule
        """
        today = datetime.now().date()
        total_pv = 0
        
        for payment in payment_schedule:
            payment_date = payment['date']
            payment_amount = payment['amount']
            
            # Calculate months between today and payment date
            months_diff = (payment_date.year - today.year) * 12 + (payment_date.month - today.month)
            
            # Apply discount factor
            if months_diff <= 0:
                # Payment is today or in the past
                discount_factor = 1.0
            else:
                discount_factor = (1 + discount_rate) ** (months_diff / 12)
            
            present_value = payment_amount / discount_factor
            total_pv += present_value
        
        return total_pv
    
    def compare_scenarios(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compare all scenarios and determine best options
        """
        scenario_a_npv = results['scenario_a']['net_present_value']
        scenario_b_npv = results['scenario_b']['net_present_value']
        litigation_npv = results['litigation']['net_expected_value']
        
        scenarios = {
            'Settlement A': scenario_a_npv,
            'Settlement B': scenario_b_npv,
            'Litigation': litigation_npv
        }
        
        # Find best financial option
        best_option = max(scenarios.keys(), key=lambda k: scenarios[k])
        best_value = scenarios[best_option]
        
        # Calculate differences
        differences = {}
        for name, value in scenarios.items():
            if name != best_option:
                differences[f'{best_option}_vs_{name}'] = best_value - value
        
        return {
            'scenarios': scenarios,
            'best_financial_option': best_option,
            'best_value': best_value,
            'value_differences': differences,
            'settlement_vs_litigation_a': scenario_a_npv - litigation_npv,
            'settlement_vs_litigation_b': scenario_b_npv - litigation_npv
        }
    
    def perform_risk_analysis(self, inputs: Dict[str, Any], results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze risk factors for settlement vs litigation
        """
        business_relationship = inputs.get('business_relationship_value', 'Not Important')
        publicity_concerns = inputs.get('publicity_concerns', 'Low Risk')
        enforcement_difficulty = inputs.get('enforcement_difficulty', 'Easy to Enforce')
        probability_success = inputs.get('probability_success', 50)
        
        # Risk scoring
        risk_factors = {}
        total_risk_score = 0
        
        # Business relationship risk
        relationship_scores = {'Critical to Maintain': 3, 'Somewhat Important': 2, 'Not Important': 0}
        relationship_risk = relationship_scores.get(business_relationship, 0)
        risk_factors['business_relationship'] = {'value': business_relationship, 'risk_score': relationship_risk}
        total_risk_score += relationship_risk
        
        # Publicity risk
        publicity_scores = {'High Risk': 3, 'Medium Risk': 2, 'Low Risk': 0}
        publicity_risk = publicity_scores.get(publicity_concerns, 0)
        risk_factors['publicity'] = {'value': publicity_concerns, 'risk_score': publicity_risk}
        total_risk_score += publicity_risk
        
        # Enforcement risk
        enforcement_scores = {'High Risk': 3, 'Moderate Risk': 2, 'Easy to Enforce': 0}
        enforcement_risk = enforcement_scores.get(enforcement_difficulty, 0)
        risk_factors['enforcement'] = {'value': enforcement_difficulty, 'risk_score': enforcement_risk}
        total_risk_score += enforcement_risk
        
        # Litigation uncertainty risk
        if probability_success < 30:
            uncertainty_risk = 3
        elif probability_success < 70:
            uncertainty_risk = 2
        else:
            uncertainty_risk = 1
        risk_factors['litigation_uncertainty'] = {'probability': probability_success, 'risk_score': uncertainty_risk}
        total_risk_score += uncertainty_risk
        
        # Overall risk assessment
        if total_risk_score >= 8:
            risk_level = 'High - Settlement Strongly Recommended'
        elif total_risk_score >= 5:
            risk_level = 'Medium - Settlement Preferred'
        elif total_risk_score >= 3:
            risk_level = 'Low-Medium - Consider Settlement'
        else:
            risk_level = 'Low - Litigation Viable'
        
        return {
            'risk_factors': risk_factors,
            'total_risk_score': total_risk_score,
            'risk_level': risk_level,
            'settlement_bias_score': total_risk_score * 1000  # Dollar value of risk bias toward settlement
        }
    
    def calculate_negotiation_metrics(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate negotiation tracking metrics
        """
        current_offer = inputs.get('current_offer', 0)
        current_demand = inputs.get('current_demand', 0)
        
        if current_offer == 0 and current_demand == 0:
            return {
                'current_offer': 0,
                'current_demand': 0,
                'midpoint': 0,
                'gap': 0,
                'gap_percentage': 0,
                'movement_needed_from_offer': 0,
                'movement_needed_from_demand': 0
            }
        
        midpoint = (current_offer + current_demand) / 2 if current_demand > 0 else current_offer
        gap = abs(current_demand - current_offer) if current_demand > current_offer else 0
        gap_percentage = (gap / current_demand * 100) if current_demand > 0 else 0
        
        # Movement needed calculations
        settlement_target = inputs.get('settlement_target', midpoint)
        movement_from_offer = max(0, settlement_target - current_offer)
        movement_from_demand = max(0, current_demand - settlement_target)
        
        return {
            'current_offer': current_offer,
            'current_demand': current_demand,
            'midpoint': midpoint,
            'gap': gap,
            'gap_percentage': gap_percentage,
            'settlement_target': settlement_target,
            'movement_needed_from_offer': movement_from_offer,
            'movement_needed_from_demand': movement_from_demand
        }
    
    def generate_recommendations(self, inputs: Dict[str, Any], results: Dict[str, Any]) -> List[str]:
        """
        Generate strategic recommendations based on analysis
        """
        recommendations = []
        
        comparison = results['comparison']
        risk_analysis = results['risk_analysis']
        
        # Financial recommendation
        best_option = comparison['best_financial_option']
        recommendations.append(f"Financially, {best_option} provides the highest net present value")
        
        # Risk-based recommendations
        if risk_analysis['total_risk_score'] >= 5:
            recommendations.append("Settlement is recommended due to significant non-financial risks")
        
        # Specific risk factors
        for factor, data in risk_analysis['risk_factors'].items():
            if data['risk_score'] >= 2:
                if factor == 'business_relationship':
                    recommendations.append("Consider settlement to preserve important business relationships")
                elif factor == 'publicity':
                    recommendations.append("Settlement may avoid negative publicity exposure")
                elif factor == 'enforcement':
                    recommendations.append("Settlement provides more certain recovery than judgment enforcement")
        
        # Probability-based advice
        probability = results['litigation']['probability_success']
        if probability < 40:
            recommendations.append("Low litigation success probability favors settlement")
        elif probability > 80:
            recommendations.append("High litigation success probability may justify trial risk")
        
        # Payment structure advice
        scenario_a = results['scenario_a']
        scenario_b = results['scenario_b']
        
        if scenario_a['payment_structure'] == 'Lump Sum' and scenario_a['net_present_value'] > scenario_b['net_present_value']:
            recommendations.append("Lump sum payment structure provides better present value")
        
        return recommendations