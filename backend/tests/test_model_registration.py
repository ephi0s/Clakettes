from app.models import ChatMute, ChatOutbox, MessageReport
from app.models.base import Base
from app.services.chat_moderation_service import ChatMute as ServiceChatMute
from app.services.chat_moderation_service import MessageReport as ServiceMessageReport
from app.services.message_queue_service import ChatOutbox as ServiceChatOutbox


def test_chat_models_registered_in_metadata():
    for name in ("message_reports", "chat_mutes", "chat_outbox"):
        assert name in Base.metadata.tables


def test_services_reexport_canonical_models():
    assert ServiceChatMute is ChatMute
    assert ServiceMessageReport is MessageReport
    assert ServiceChatOutbox is ChatOutbox
