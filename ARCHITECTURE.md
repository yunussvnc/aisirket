# Mimari

FastAPI, aynı kökenden sunulan HTML ve JavaScript panelini besler. SQLAlchemy ve
Alembic PostgreSQL şemasını yönetir. Worker görevleri PostgreSQL satır kilidi ve
süreli çalışma hakkıyla alır. Her görev en fazla üç kez denenir. Başarılı görev,
sonucu, iç mesajı ve audit kaydını aynı işlemde kaydeder.
