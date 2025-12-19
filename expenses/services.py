from decimal import Decimal
from django.db import transaction
from django.contrib.auth.models import User
from .models import Expense, ExpenseSplit
from collections import defaultdict
import heapq


class ExpenseService:

    @staticmethod
    @transaction.atomic
    def create_expense(data, user, group):
        """
        Creates an expense and calculates individual splits.
        data format expected:
        {
            "description": "Lunch",
            "amount": 100,
            "split_type": "EQUAL",
            "splits": [
                {"user_id": 1},
                {"user_id": 2}
            ]
            # OR for EXACT: [{"user_id": 1, "amount": 60}, {"user_id": 2, "amount": 40}]
            # OR for PERCENT: [{"user_id": 1, "percent": 50}, {"user_id": 2, "percent": 50}]
        }
        """
        amount = Decimal(data['amount'])
        split_type = data['split_type']
        raw_splits = data['splits']
        if 'payer_id' in data:
            payer_user = User.objects.get(pk=data['payer_id'])
        else:
            payer_user = user


        expense = Expense.objects.create(
            group=group,
            payer=payer_user,
            description=data['description'],
            amount=amount,
            split_type=split_type
        )

        final_splits = []

        if split_type == Expense.SplitType.EQUAL:
            # Logic: Divide total by number of users involved
            num_users = len(raw_splits)
            share = round(amount / num_users, 2)
            # Handle rounding penny issues by adding remainder to first person
            remainder = amount - (share * num_users)

            for index, split_data in enumerate(raw_splits):
                owed = share + (remainder if index == 0 else 0)
                final_splits.append(ExpenseSplit(
                    expense=expense, user_id=split_data['user_id'], amount_owed=owed
                ))

        elif split_type == Expense.SplitType.EXACT:
            # Logic: Validate amounts sum to total
            total_split = sum(Decimal(s['amount']) for s in raw_splits)
            if total_split != amount:
                raise ValueError("Split amounts do not equal total expense amount.")

            for split_data in raw_splits:
                final_splits.append(ExpenseSplit(
                    expense=expense, user_id=split_data['user_id'], amount_owed=split_data['amount']
                ))

        elif split_type == Expense.SplitType.PERCENT:
            # Logic: Validate percentages sum to 100
            total_percent = sum(Decimal(s['percent']) for s in raw_splits)
            if total_percent != 100:
                raise ValueError("Percentages do not sum to 100.")

            for split_data in raw_splits:
                owed = (amount * Decimal(split_data['percent'])) / 100
                final_splits.append(ExpenseSplit(
                    expense=expense, user_id=split_data['user_id'], amount_owed=owed,
                    share_percent=split_data['percent']
                ))

        ExpenseSplit.objects.bulk_create(final_splits)
        return expense


class BalanceService:
    @staticmethod
    def get_simplified_balances(group_id):
        """
        Calculates the minimum transactions required to settle all debts in a group.
        Returns a list: [{'from': user_id, 'to': user_id, 'amount': X}]
        """
        # 1. Calculate Net Balance for each user
        # Net Balance = (Amount Paid by User) - (Amount Consumed by User)
        balances = defaultdict(Decimal)

        # Add credits (User paid for the group)
        expenses = Expense.objects.filter(group_id=group_id)
        for exp in expenses:
            balances[exp.payer_id] += exp.amount

        # Subtract debits (User consumed a share)
        splits = ExpenseSplit.objects.filter(expense__group_id=group_id)
        for split in splits:
            balances[split.user_id] -= split.amount_owed

        # 2. Separate into Debtors and Creditors
        debtors = []
        creditors = []

        for user_id, amount in balances.items():
            if amount < 0:
                # User owes money
                heapq.heappush(debtors, (amount, user_id))
            elif amount > 0:
                # User is owed money
                # We use negative amount for max-heap behavior with python's min-heap
                heapq.heappush(creditors, (-amount, user_id))

                # 3. Greedy Graph Algorithm for Simplification
        transactions = []

        while debtors and creditors:
            debt_amount, debtor_id = heapq.heappop(debtors)
            credit_amount, creditor_id = heapq.heappop(creditors)

            # credit_amount is stored as negative in heap, flip it back
            credit_amount = -credit_amount

            # The amount to settle is the minimum of what is owed vs what is sort
            settlement_amount = min(-debt_amount, credit_amount)

            # Record transaction
            transactions.append({
                "from_user": debtor_id,
                "to_user": creditor_id,
                "amount": settlement_amount
            })

            # Update remaining balances
            remaining_debt = debt_amount + settlement_amount
            remaining_credit = credit_amount - settlement_amount

            if remaining_debt < -0.01:  # Threshold for floating point errors
                heapq.heappush(debtors, (remaining_debt, debtor_id))

            if remaining_credit > 0.01:
                heapq.heappush(creditors, (-remaining_credit, creditor_id))

        return transactions