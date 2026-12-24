from app.service import summary


def render(items):
    report, total = summary(items)
    return f"count={report['count']} total={total}"
