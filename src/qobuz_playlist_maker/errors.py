class AppError(Exception):

    exit_code = 1


class UsageError(AppError):

    exit_code = 2
