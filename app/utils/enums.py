from enum import Enum


class SearchStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING_MANUAL = "pending_manual"
    REJECTED = "rejected"