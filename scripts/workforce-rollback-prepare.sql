-- Otonom iş gücü geri alma hazırlığı (alembic downgrade 0012 ÖNCESİ).
--
-- Amaç: 0013-0019 tablolarını silmeden önce yeni türdeki bekleyen/çalışan görevleri iptal etmek ve
-- zamanlamaları kapatmak; böylece eski sürüm worker'ı tanımadığı görev türlerini tekrar tekrar almaz.
-- Bu betik veri SİLMEZ; yalnız durum günceller. Tabloların silinmesini `alembic downgrade 0012` yapar.
--
-- Kullanım (önce web ve worker durdurulur, yedek alınır; ayrıntı: WORKFORCE_API.md "Geri alma"):
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/workforce-rollback-prepare.sql
--
-- Bu betik yalnız bilinçli bir geri alma sırasında çalıştırılır; geliştirme/test veritabanları dışında
-- otomatik çalıştırılmaz.

BEGIN;

SELECT pg_advisory_xact_lock(731527);  -- backend.workflow.lock_operations ile aynı kilit

-- 1) Planlı işleri kapat (tablo 0018 ile gelir; downgrade bu tabloyu siler).
UPDATE schedules SET enabled = false, next_run_at = NULL WHERE enabled OR next_run_at IS NOT NULL;

-- 2) Yeni türdeki sıradaki/çalışan görevleri iptal et.
WITH cancelled AS (
    UPDATE tasks
       SET status = 'cancelled', lease_until = NULL
     WHERE kind IN ('atlas_orchestrate', 'agent_work', 'atlas_synthesize', 'meeting_round', 'meeting_conclude', 'tool_call')
       AND status IN ('queued', 'running')
 RETURNING id, goal_id
)
INSERT INTO audit_logs (goal_id, task_id, event)
SELECT goal_id, id, 'rollback_cancelled' FROM cancelled;

-- 3) Sonuç özeti: iptal edilemeyen (queued/running) yeni tür görev kalmamalı.
SELECT kind, status, count(*) AS adet
  FROM tasks
 WHERE kind IN ('atlas_orchestrate', 'agent_work', 'atlas_synthesize', 'meeting_round', 'meeting_conclude', 'tool_call')
 GROUP BY kind, status
 ORDER BY kind, status;

COMMIT;
