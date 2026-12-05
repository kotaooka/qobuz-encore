class EncoreError(Exception):

    exit_code = 1


class UsageError(EncoreError):

    exit_code = 2
