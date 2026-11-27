from enum import StrEnum

class ResultStatus(StrEnum):
    SUCCESS = "success"
    NEED_CONNECT = "need_connect"
    NOT_CREATOR = "not_creator"
    ALREADY_BOUND = "already_bound"
    STALE = "stale"