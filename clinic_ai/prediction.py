from datetime import date, datetime
from django.utils import timezone

from home.models import appointmenthistory, AppointmentNoShow, bookappointment


def features(day, time):
    try:
        return [date.fromisoformat(day).weekday(), datetime.strptime(time.upper(), "%I:%M %p").hour]
    except (ValueError, AttributeError, TypeError):
        return None


def train_and_predict():
    try:
        import pandas as pd
        from sklearn.dummy import DummyClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import balanced_accuracy_score, roc_auc_score
        from sklearn.model_selection import train_test_split
    except ImportError:
        return {"note": "Optional prediction dependencies are not installed.", "rows": []}
    rows = []
    for day, time in appointmenthistory.objects.values_list("appdate", "apptime"):
        feature = features(day, time)
        if feature:
            rows.append(feature + [0])
    for day, time in AppointmentNoShow.objects.values_list("appointment_date", "appointment_time"):
        feature = features(day, time)
        if feature:
            rows.append(feature + [1])
    data = pd.DataFrame(rows, columns=["weekday", "hour", "no_show"])
    if len(data) < 100 or data["no_show"].value_counts().min() < 15 or data["no_show"].nunique() < 2:
        return {"note": "Insufficient labeled data: at least 100 completed or missed appointments and 15 of each outcome are required.", "rows": []}
    x = data[["weekday", "hour"]]
    y = data["no_show"]
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=.25, random_state=42, stratify=y)
    models = {"baseline": DummyClassifier(strategy="prior"), "logistic regression": LogisticRegression(class_weight="balanced")}
    metrics = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        metrics[name] = {"balanced_accuracy": round(balanced_accuracy_score(y_test, model.predict(x_test)), 3),
                         "roc_auc": round(roc_auc_score(y_test, model.predict_proba(x_test)[:, 1]), 3)}
    if metrics["logistic regression"]["roc_auc"] <= .55:
        return {"note": "Validation did not demonstrate sufficient predictive value. No probabilities displayed.", "rows": [], "metrics": metrics}
    predictions = []
    for appointment in bookappointment.objects.filter(appdate__gte=timezone.localdate().isoformat()).order_by("appdate")[:100]:
        feature = features(appointment.appdate, appointment.apptime)
        if feature:
            probability = models["logistic regression"].predict_proba(pd.DataFrame([feature], columns=x.columns))[0][1]
            predictions.append({"label": f"Appointment {appointment.pk}", "appointment_id": appointment.pk, "value": round(float(probability) * 100, 1)})
    return {"note": "Estimated no-show risk (%) for reminder prioritization only, based on weekday and hour. Do not deny bookings.",
            "rows": predictions, "metrics": metrics}
