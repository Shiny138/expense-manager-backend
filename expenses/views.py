from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Group, Expense
from django.contrib.auth.models import User

from .serializers import (
    GroupSerializer, UserSerializer, ExpenseInputSerializer,
    SimplifyResponseSerializer, ExpenseListSerializer # <--- Add this
)
from .services import ExpenseService, BalanceService
from django.shortcuts import render

class GroupViewSet(viewsets.ModelViewSet):
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    # serializer_class = GroupSerializer (Assuming you have a basic model serializer)

    @action(detail=True, methods=['post'])
    def add_expense(self, request, pk=None):
        """
        POST /groups/{id}/add_expense/
        """
        group = self.get_object()
        serializer = ExpenseInputSerializer(data=request.data)

        if serializer.is_valid():
            try:
                # Pass current logged in user as payer (or pass in body if flexible)
                expense = ExpenseService.create_expense(
                    serializer.validated_data,
                    user=request.user,
                    group=group
                )
                return Response({"status": "Expense added"}, status=status.HTTP_201_CREATED)
            except ValueError as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def balances(self, request, pk=None):
        """
        GET /groups/{id}/balances/
        Returns the simplified list of who owes whom.
        """
        group = self.get_object()
        transactions = BalanceService.get_simplified_balances(group.id)
        serializer = SimplifyResponseSerializer(transactions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def settle_up(self, request, pk=None):
        """
        POST /groups/{id}/settle_up/
        Records a payment between two users to clear debt.
        Payload: { "to_user_id": 2, "amount": 50 }
        """
        group = self.get_object()
        payer_id = request.data.get('from_user_id')
        if payer_id:
            payer = User.objects.get(id=payer_id)
        else:
            payer = request.user

        payee_id = request.data.get('to_user_id')
        amount = request.data.get('amount')

        data = {
            "description": "Settlement",
            "amount": amount,
            "split_type": "EXACT",
            "splits": [{"user_id": payee_id, "amount": amount}]
        }

        ExpenseService.create_expense(data, user=payer, group=group)
        return Response({"status": "Settled up"}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """
        GET /groups/{id}/history/
        """
        group = self.get_object()
        expenses = group.expenses.all().order_by('-created_at')
        serializer = ExpenseListSerializer(expenses, many=True)
        return Response(serializer.data)

# expenses/views.py (Add this to the bottom)

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    # We override create to handle password automatically
    def create(self, request, *args, **kwargs):
        username = request.data.get('username')
        if not username:
             return Response({'error': 'Username required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            # Create user with a dummy password so we don't need complex auth logic right now
            user = User.objects.create_user(username=username, password='password123')
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


def home(request):
    return render(request, 'expenses/index.html')