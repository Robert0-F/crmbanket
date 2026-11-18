from crm.models import Event


class OverlapError(Exception):
    def __init__(self, other: Event):
        self.other = other
        super().__init__(
            f"Дата занята другой бронью (#{other.pk})."
        )


def find_booked_overlap(starts_at, ends_at, exclude_pk=None) -> Event | None:
    """Half-open overlap: starts_at < other.ends_at AND ends_at > other.starts_at."""
    qs = Event.objects.filter(status=Event.Status.BOOKED)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    qs = qs.filter(starts_at__lt=ends_at, ends_at__gt=starts_at)
    return qs.select_related("client").first()


def assert_no_booked_overlap(starts_at, ends_at, exclude_pk=None) -> None:
    other = find_booked_overlap(starts_at, ends_at, exclude_pk=exclude_pk)
    if other:
        raise OverlapError(other)
