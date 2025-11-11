from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import HourlyLog, Penalty
from .serializers import HourlyLogSerializer, PenaltySerializer, PayPenaltySerializer
from feat.attendance.models import Shift, Attendance
from feat.attendance.permissions import IsManagerHR, IsEmployeeSelfOrManagerHR


class HourlyLogCreateAPIView(generics.CreateAPIView):
    queryset = HourlyLog.objects.all()
    serializer_class = HourlyLogSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(employee=self.request.user)


class PenaltyListView(generics.ListAPIView):
    serializer_class = PenaltySerializer
    permission_classes = [IsAuthenticated, IsEmployeeSelfOrManagerHR]

    def get_queryset(self):
        queryset = Penalty.objects.all()
        employee_id = self.request.query_params.get('employee_id', None)

        if self.request.user.is_staff:
            if employee_id:
                queryset = queryset.filter(employee_id=employee_id)
        else:
            queryset = queryset.filter(employee=self.request.user)
            if employee_id and str(self.request.user.id) != employee_id:
                return Penalty.objects.none()
        return queryset


class PayPenaltyView(APIView):
    permission_classes = [IsAuthenticated, IsEmployeeSelfOrManagerHR]
    serializer_class = PayPenaltySerializer

    def post(self, request, pk, *args, **kwargs):
        penalty = get_object_or_404(Penalty, pk=pk)
        self.check_object_permissions(request, penalty)

        if penalty.is_paid:
            return Response({"detail": "This penalty has already been paid."}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction_id = serializer.validated_data['transaction_id']

        penalty.is_paid = True
        penalty.paid_at = timezone.now()
        penalty.transaction_id = transaction_id
        penalty.save()

        return Response(PenaltySerializer(penalty).data, status=status.HTTP_200_OK)
