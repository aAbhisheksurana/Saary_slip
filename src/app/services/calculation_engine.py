"""Payslip calculation engine for computing allowances and deductions."""

from typing import Dict, List, Tuple
from decimal import Decimal


class CalculationEngine:
    """Handles automatic calculation of allowances and deductions."""

    @staticmethod
    def calculate_allowances(
        basic_pay: Decimal,
        allowance_rules: List[Dict],
        manual_overrides: Dict[str, Decimal] = None,
    ) -> Dict[str, Decimal]:
        """
        Calculate allowances based on rules.

        Args:
            basic_pay: Base salary
            allowance_rules: List of allowance rule dicts with 'name', 'category', 'default_value'
            manual_overrides: Manual override values for specific allowances

        Returns:
            Dictionary of allowance names to amounts
        """
        allowances = {}

        for rule in allowance_rules:
            name = rule.get("name", "")
            category = rule.get("category", "fixed")
            default_value = Decimal(str(rule.get("default_value", 0)))

            if category == "fixed":
                allowances[name] = default_value
            elif category == "percentage_of_basic":
                percentage = default_value
                allowances[name] = (basic_pay * percentage) / Decimal(100)

        # Apply manual overrides
        if manual_overrides:
            allowances.update(manual_overrides)

        return allowances

    @staticmethod
    def calculate_freelancer_taxes(
        basic_pay: Decimal,
        gst_rate: Decimal,
        tds_rate: Decimal,
        firm_state: str = "",
        freelancer_state: str = "",
        gst_mode_override: str = "Auto",
    ) -> Tuple[Dict[str, Decimal], Dict[str, Decimal]]:
        """
        Calculate GST (CGST+SGST or IGST) and TDS for Freelancers.

        Args:
            basic_pay: Retainer / Base Fee
            gst_rate: Total GST percentage (e.g. 18.0)
            tds_rate: TDS percentage (e.g. 10.0)
            firm_state: Company state
            freelancer_state: Freelancer state
            gst_mode_override: 'Auto', 'CGST + SGST', 'IGST', 'No GST'

        Returns:
            Tuple of (allowances_dict_with_gst, deductions_dict_with_tds)
        """
        allowances = {}
        deductions = {}

        # 1. Determine GST Mode
        mode = gst_mode_override
        if mode == "Auto":
            f_state = (firm_state or "").strip().lower()
            e_state = (freelancer_state or "").strip().lower()
            if f_state and e_state and f_state == e_state:
                mode = "CGST + SGST"
            elif f_state and e_state and f_state != e_state:
                mode = "IGST"
            else:
                mode = "CGST + SGST"  # default fallback if not specified

        # 2. Calculate GST
        if mode != "No GST" and gst_rate > 0:
            if mode == "CGST + SGST":
                half_rate = gst_rate / Decimal(2)
                cgst_amt = (basic_pay * half_rate) / Decimal(100)
                sgst_amt = (basic_pay * half_rate) / Decimal(100)
                allowances[f"CGST ({half_rate:g}%)"] = cgst_amt
                allowances[f"SGST ({half_rate:g}%)"] = sgst_amt
            else:  # IGST
                igst_amt = (basic_pay * gst_rate) / Decimal(100)
                allowances[f"IGST ({gst_rate:g}%)"] = igst_amt

        # 3. Calculate TDS on basic_pay
        if tds_rate > 0:
            tds_amt = (basic_pay * tds_rate) / Decimal(100)
            deductions[f"TDS ({tds_rate:g}%)"] = tds_amt

        return allowances, deductions

    @staticmethod
    def calculate_deductions(
        basic_pay: Decimal,
        total_allowances: Decimal,
        deduction_rules: List[Dict],
        manual_overrides: Dict[str, Decimal] = None,
    ) -> Dict[str, Decimal]:
        """
        Calculate deductions based on rules.

        Args:
            basic_pay: Base salary
            total_allowances: Sum of all allowances
            deduction_rules: List of deduction rule dicts
            manual_overrides: Manual override values

        Returns:
            Dictionary of deduction names to amounts
        """
        deductions = {}
        gross_pay = basic_pay + total_allowances

        for rule in deduction_rules:
            name = rule.get("name", "")
            category = rule.get("category", "fixed")
            default_value = Decimal(str(rule.get("default_value", 0)))

            if category == "fixed":
                deductions[name] = default_value
            elif category == "percentage_of_gross":
                percentage = default_value
                deductions[name] = (gross_pay * percentage) / Decimal(100)
            elif category == "percentage_of_basic":
                percentage = default_value
                deductions[name] = (basic_pay * percentage) / Decimal(100)

        # Apply manual overrides
        if manual_overrides:
            deductions.update(manual_overrides)

        return deductions

    @staticmethod
    def calculate_gross_pay(basic_pay: Decimal, allowances: Dict[str, Decimal]) -> Decimal:
        """Calculate gross pay (basic + all allowances)."""
        return basic_pay + sum(allowances.values())

    @staticmethod
    def calculate_net_pay(
        basic_pay: Decimal,
        allowances: Dict[str, Decimal],
        deductions: Dict[str, Decimal],
    ) -> Decimal:
        """Calculate net pay (gross - total deductions)."""
        gross = CalculationEngine.calculate_gross_pay(basic_pay, allowances)
        total_deductions = sum(deductions.values())
        return gross - total_deductions

    @staticmethod
    def convert_to_words(amount: Decimal) -> str:
        """
        Convert amount in rupees to words (e.g., 120000 -> 'One Lakh Twenty Thousand').

        Args:
            amount: Amount to convert

        Returns:
            Amount in words
        """
        amount_int = int(amount)

        ones = [
            "",
            "One",
            "Two",
            "Three",
            "Four",
            "Five",
            "Six",
            "Seven",
            "Eight",
            "Nine",
        ]
        tens = [
            "",
            "",
            "Twenty",
            "Thirty",
            "Forty",
            "Fifty",
            "Sixty",
            "Seventy",
            "Eighty",
            "Ninety",
        ]
        scales = ["", "Thousand", "Lakh", "Crore"]

        def convert_group(num):
            """Convert a group of up to 3 digits."""
            if num == 0:
                return ""
            elif num < 10:
                return ones[num]
            elif num < 20:
                teens = [
                    "Ten",
                    "Eleven",
                    "Twelve",
                    "Thirteen",
                    "Fourteen",
                    "Fifteen",
                    "Sixteen",
                    "Seventeen",
                    "Eighteen",
                    "Nineteen",
                ]
                return teens[num - 10]
            elif num < 100:
                return tens[num // 10] + (
                    " " + ones[num % 10] if num % 10 != 0 else ""
                )
            else:
                return (
                    ones[num // 100]
                    + " Hundred"
                    + (
                        " " + convert_group(num % 100)
                        if num % 100 != 0
                        else ""
                    )
                )

        if amount_int == 0:
            return "Zero"

        # Split into groups (ones, tens, hundreds, thousands, ten thousands, etc.)
        groups = []
        scale_index = 0

        while amount_int > 0 and scale_index < len(scales):
            if scale_index == 0:
                group = amount_int % 1000
                amount_int //= 1000
            else:
                group = amount_int % 100
                amount_int //= 100

            if group > 0:
                groups.append((convert_group(group), scales[scale_index]))
            scale_index += 1

        groups.reverse()

        # Build the final string
        words = []
        for value, scale in groups:
            if scale:
                words.append(value + " " + scale)
            else:
                words.append(value)

        return " ".join(words).strip() + " Only"
