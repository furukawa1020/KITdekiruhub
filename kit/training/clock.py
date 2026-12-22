from math import ceil
from time import monotonic


def display(seconds):
    value = ceil(abs(seconds))
    return ("残り " if seconds > 0 else "時間超過 +") + f"{value//60:02d}:{value%60:02d}"


def track(widget, start, minutes):
    def refresh():
        left = minutes*60 - (monotonic()-start)
        widget.configure(text=display(left), fg="#A42642" if left <= 30 else "#6845CF")
        widget.timer = widget.after(500, refresh)

    refresh()
    widget.bind("<Destroy>", lambda e: widget.after_cancel(widget.timer))
