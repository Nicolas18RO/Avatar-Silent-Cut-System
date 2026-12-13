from enum import StrEnum


class EncoderMode(StrEnum):
    STREAM_COPY = "stream_copy"
    NVENC = "nvenc"
    QSV = "qsv"
    AMF = "amf"
    CPU = "cpu"
