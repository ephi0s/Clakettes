"""Abstracción de proveedor de pago (patrón strategy).

``PAYMENTS_PROVIDER`` selecciona la implementación: ``mock`` (por defecto),
``stripe`` o ``redsys``. Solo ``mock`` funciona sin configuración extra;
los otros dos fallan pronto con un mensaje claro hasta que se proporcionen claves/SDK.
"""

import secrets
from abc import ABC, abstractmethod

from app.config import settings
from app.models.payment import Payment


class ProviderNotConfigured(Exception):
    """Se lanza cuando se selecciona un proveedor pero faltan sus credenciales/SDK."""


class PaymentConfirmationError(Exception):
    """Se lanza cuando un proveedor no puede validar una respuesta de confirmación."""


class PaymentProvider(ABC):
    """Contrato de checkout + confirmación que debe implementar cada pasarela."""

    name: str = ""

    @abstractmethod
    def create_checkout(self, amount: float, currency: str) -> tuple[str, str]:
        """Crea un checkout y devuelve ``(provider_ref, checkout_url)``."""

    @abstractmethod
    def confirm(self, payment: Payment, response: dict | None = None) -> str:
        """Devuelve el estado canónico: ``paid``, ``failed`` o ``pending``."""


class MockPaymentProvider(PaymentProvider):
    name = "mock"

    def create_checkout(self, amount: float, currency: str) -> tuple[str, str]:
        ref = f"mock_{secrets.token_hex(8)}"
        return ref, f"mock://pay/{ref}"

    def confirm(self, payment: Payment, response: dict | None = None) -> str:
        if (payment.amount or 0) <= 0:
            return "failed"
        if settings.is_production or getattr(settings, "MOCK_PAYMENTS_FORCE_FAIL", False):
            return "failed"
        return "paid"


class StripePaymentProvider(PaymentProvider):
    """Stub de Stripe Checkout (https://docs.stripe.com/checkout).

    Requiere ``pip install stripe`` más ``STRIPE_SECRET_KEY`` (y
    ``STRIPE_WEBHOOK_SECRET`` para verificar ``/payments/webhook/stripe``).
    Hasta entonces cada operación lanza :class:`ProviderNotConfigured`.
    """

    name = "stripe"

    def _client(self):
        try:
            import stripe
        except ImportError:
            raise ProviderNotConfigured("Stripe seleccionado pero el paquete 'stripe' no está instalado")
        if not settings.STRIPE_SECRET_KEY:
            raise ProviderNotConfigured("Stripe seleccionado pero falta STRIPE_SECRET_KEY")
        stripe.api_key = settings.STRIPE_SECRET_KEY
        return stripe

    def create_checkout(self, amount: float, currency: str) -> tuple[str, str]:
        stripe = self._client()
        base = (settings.PUBLIC_BASE_URL or "").strip().rstrip("/") or "http://localhost:8000"
        session = stripe.checkout.Session.create(
            mode="payment",
            line_items=[
                {
                    "price_data": {
                        "currency": currency.lower(),
                        "product_data": {"name": "Pago Clakettes"},
                        "unit_amount": int(round(amount * 100)),
                    },
                    "quantity": 1,
                }
            ],
            success_url=f"{base}/payments/success/{{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{base}/payments/cancel",
        )
        return session.id, session.url

    def confirm(self, payment: Payment, response: dict | None = None) -> str:
        stripe = self._client()
        session = stripe.checkout.Session.retrieve(payment.provider_ref)
        return "paid" if session.payment_status == "paid" else "pending"

    def verify_webhook(self, payload: bytes, signature: str) -> dict | None:
        """Devuelve el evento de Stripe si ``signature`` es válida; en caso contrario, None."""
        stripe = self._client()
        if not settings.STRIPE_WEBHOOK_SECRET:
            raise ProviderNotConfigured("STRIPE_WEBHOOK_SECRET no está configurado")
        try:
            event = stripe.Webhook.construct_event(payload, signature, settings.STRIPE_WEBHOOK_SECRET)
        except (ValueError, stripe.error.SignatureVerificationError):
            return None
        return {"id": event["id"], "type": event["type"], "object": event["data"]["object"]}


class RedsysPaymentProvider(PaymentProvider):
    """Stub de redirección Redsys (HMAC_SHA256_V1, sin SDK).

    Requiere ``REDSYS_MERCHANT_CODE`` + ``REDSYS_SECRET_KEY`` (base64 del banco).
    La firma sigue el protocolo del banco; validar contra el sandbox
    (sis-t.redsys.es) antes de producción.
    """

    name = "redsys"
    signature_version = "HMAC_SHA256_V1"

    def _config(self) -> None:
        if not settings.REDSYS_MERCHANT_CODE or not settings.REDSYS_SECRET_KEY:
            raise ProviderNotConfigured("Redsys seleccionado pero faltan REDSYS_MERCHANT_CODE / REDSYS_SECRET_KEY")

    @staticmethod
    def _derive_key(secret_b64: str, order: str) -> bytes:
        import base64

        try:
            from cryptography.hazmat.decrepit.ciphers.algorithms import TripleDES
        except ImportError:
            from cryptography.hazmat.primitives.ciphers.algorithms import TripleDES
        from cryptography.hazmat.primitives.ciphers import Cipher, modes

        key = base64.b64decode(secret_b64 + "=" * (-len(secret_b64) % 4))
        cipher = Cipher(TripleDES(key), modes.CBC(b"\0" * 8))
        encryptor = cipher.encryptor()
        padded = order.encode() + b"\0" * ((8 - len(order) % 8) % 8)
        return encryptor.update(padded) + encryptor.finalize()

    @classmethod
    def sign_parameters(cls, secret_b64: str, order: str, params_b64: str) -> str:
        import base64
        import hashlib
        import hmac

        derived = cls._derive_key(secret_b64, order)
        digest = hmac.new(derived, params_b64.encode(), hashlib.sha256).digest()
        return base64.b64encode(digest).decode()

    @classmethod
    def encode_parameters(cls, params: dict) -> str:
        import base64
        import json

        return base64.b64encode(json.dumps(params).encode()).decode()

    def create_checkout(self, amount: float, currency: str, pay_methods: str = "C") -> tuple[str, str]:
        """Construye una URL de redirección Redsys firmada.

        ``pay_methods`` selecciona el medio: ``"C"`` tarjeta (por defecto), ``"z"`` Bizum
        (debe estar habilitado en la cuenta de comercio; no requiere integración aparte).
        """
        import time
        from urllib.parse import quote

        self._config()
        order = time.strftime("%H%M%S") + f"{secrets.randbelow(10**6):06d}"
        params = {
            "DS_MERCHANT_AMOUNT": str(int(round(amount * 100))),
            "DS_MERCHANT_ORDER": order,
            "DS_MERCHANT_MERCHANTCODE": settings.REDSYS_MERCHANT_CODE,
            "DS_MERCHANT_CURRENCY": settings.REDSYS_CURRENCY,
            "DS_MERCHANT_TRANSACTIONTYPE": "0",
            "DS_MERCHANT_TERMINAL": settings.REDSYS_TERMINAL,
            "DS_MERCHANT_MERCHANTURL": "",
            "DS_MERCHANT_PAYMETHODS": pay_methods,
        }
        params_b64 = self.encode_parameters(params)
        signature = self.sign_parameters(settings.REDSYS_SECRET_KEY, order, params_b64)
        host = "sis-t.redsys.es:25443" if settings.REDSYS_SANDBOX else "sis.redsys.es"
        url = f"https://{host}/sis/realizarPago"
        query = (
            f"?Ds_SignatureVersion={self.signature_version}"
            f"&Ds_MerchantParameters={quote(params_b64, safe='')}"
            f"&Ds_Signature={quote(signature, safe='')}"
        )
        return order, url + query

    def confirm(self, payment: Payment, response: dict | None = None) -> str:
        if not response:
            return "pending"
        params_b64 = str(response.get("Ds_MerchantParameters") or response.get("ds_merchant_parameters") or "")
        signature_b64 = str(response.get("Ds_Signature") or response.get("ds_signature") or "")
        signature_version = str(response.get("Ds_SignatureVersion") or response.get("ds_signature_version") or "")
        payload = self.verify_response(params_b64, signature_b64, signature_version)
        if payload is None:
            raise PaymentConfirmationError("Firma de respuesta de Redsys inválida")
        order = str(payload.get("Ds_Order", payload.get("DS_MERCHANT_ORDER", "")))
        if payment.provider_ref and order != payment.provider_ref:
            raise PaymentConfirmationError("El pedido de la respuesta de Redsys no coincide con el pago")
        return "paid" if self.is_paid(payload) else "pending"

    def verify_response(self, params_b64: str, signature_b64: str, signature_version: str) -> dict | None:
        """Valida una notificación de Redsys; devuelve el payload (dict) o None si no es válida."""
        import base64
        import json

        self._config()
        if signature_version != self.signature_version:
            return None
        try:
            payload = json.loads(base64.b64decode(params_b64).decode())
        except (ValueError, KeyError):
            return None
        order = str(payload.get("Ds_Order", payload.get("DS_MERCHANT_ORDER", "")))
        if not order:
            return None
        expected = self.sign_parameters(settings.REDSYS_SECRET_KEY, order, params_b64)
        if not secrets.compare_digest(expected, signature_b64.replace("_", "/").replace("-", "+")):
            return None
        return payload

    @staticmethod
    def is_paid(payload: dict) -> bool:
        """Ds_Response 0000-0099 significa autorizado."""
        try:
            return 0 <= int(str(payload.get("Ds_Response", ""))) <= 99
        except (TypeError, ValueError):
            return False


_PROVIDERS: dict[str, type[PaymentProvider]] = {
    MockPaymentProvider.name: MockPaymentProvider,
    StripePaymentProvider.name: StripePaymentProvider,
    RedsysPaymentProvider.name: RedsysPaymentProvider,
}


def get_provider(name: str | None = None) -> PaymentProvider:
    """Instancia el proveedor configurado; ValueError si el nombre es desconocido."""
    selected = (name or settings.PAYMENTS_PROVIDER or "mock").lower()
    if selected == "mock" and settings.is_production:
        raise ProviderNotConfigured("Los pagos mock no están permitidos en producción")
    cls = _PROVIDERS.get(selected)
    if cls is None:
        raise ValueError(f"PAYMENTS_PROVIDER desconocido '{selected}' (mock|stripe|redsys)")
    return cls()
