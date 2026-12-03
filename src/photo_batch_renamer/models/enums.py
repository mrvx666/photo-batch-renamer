from enum import Enum


class SaveMode(str, Enum):
    COPY = "copy"
    MOVE = "move"
    RENAME_IN_PLACE = "rename_in_place"
