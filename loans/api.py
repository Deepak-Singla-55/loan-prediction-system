from uuid import NAMESPACE_URL, UUID, uuid5

from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from .access import applications_for
from .serializers import LoanApplicationSerializer


class ApplicationAPI(generics.GenericAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = LoanApplicationSerializer

    @method_decorator(never_cache)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get_queryset(self):
        return applications_for(self.request.user).order_by("-date_applied", "-pk")


class ApplicationListAPI(ApplicationAPI, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        # Each account has its own key space, independent of browser form tokens.
        key = self.request.headers.get("Idempotency-Key")
        token = None
        if key:
            try:
                token = uuid5(NAMESPACE_URL, f"loansense:api:{self.request.user.pk}:{UUID(key)}")
            except ValueError as exc:
                raise ValidationError({"Idempotency-Key": "Use a UUID."}) from exc
        try:
            with transaction.atomic():
                serializer.save(owner=self.request.user, submission_token=token)
        except IntegrityError as exc:
            if token and self.get_queryset().filter(submission_token=token).exists():
                raise ValidationError({"Idempotency-Key": "This submission has already been saved."}) from exc
            raise


class ApplicationDetailAPI(ApplicationAPI, generics.RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.select_for_update() if self.request.method in {"PUT", "PATCH"} else queryset

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

