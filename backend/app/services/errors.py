from backend.app.repositories.errors import RepositoryError


class IncompleteProfileError(RepositoryError):
    """
    The portfolio is missing information the engine needs. `problems` is a list of
    {"field": ..., "message": ...} so the UI can point the user at exactly what to fill in.
    """

    def __init__(self, problems: list[dict]):
        self.problems = problems
        super().__init__("Please complete your profile first: " + "; ".join(p["message"] for p in problems))
