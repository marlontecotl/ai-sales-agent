# ADR-003: Railway como plataforma de deploy

- Fecha: 2026-04-14
- Estado: Aceptado
- Deciders: Marlon

## Contexto

El repo hermano `enterprise-chatbot-api` estaba desplegado en DigitalOcean App Platform (~$12 USD/mes, pausado). Ahora necesitamos plataforma para el MVP con criterios: (a) costo bajo en fase sin clientes, (b) Postgres gestionado, (c) TLS automático, (d) friction mínima de deploy.

Opciones serias:
- DigitalOcean App Platform — Postgres addon extra, $12+.
- Railway — bundled Postgres, $5-10.
- Fly.io — free tier agresivo pero más complejo de setup.
- Render — similar a Railway pero plan free con cold starts.
- AWS / GCP — poder full pero setup y costo desproporcionados al MVP.

## Decisión

**Railway** para los entornos local/staging/production. Configurado vía `railway.json` + Dockerfile. Postgres en el mismo proyecto, variable `${{ Postgres.DATABASE_URL }}` conecta app→db automáticamente.

## Consecuencias

**Positivas:**
- $5-10 USD/mes all-in. Caben muchos meses en el budget de $10k MXN.
- Deploy en minutos, rollback en un clic.
- Postgres gestionado con backups manuales (backup automático por script nuestro en IT-003).
- TLS automático.

**Negativas:**
- Plan Hobby tiene SLA 99.5%, no 99.9%. Aceptable en fase MVP; upgrade a Pro $20/mes si cliente exige más.
- No hay Postgres read replicas en Hobby.
- Región única (us-east). Latencia CDMX ~80ms — tolerable.
- Sin multi-región → fallback manual si us-east cae.

**A vigilar:**
- Si >100 convos/min sostenidos, revisar upgrade de plan DB.
- Backups propios (IT-003) porque Railway Hobby no los hace automáticos.

## Alternativas consideradas

- **DigitalOcean**: ya conocido pero más caro, sin ventaja técnica real.
- **Fly.io**: free tier atractivo pero networking más complejo. Descartado por tiempo de aprendizaje.
- **AWS**: descartado por over-engineering para MVP.

## Criterio de revisión

Revisar esta decisión cuando cualquiera ocurra:
1. Costo mensual Railway supera $50 USD sostenidos.
2. Necesitamos multi-región.
3. 5to cliente — quizá vale ya migrar a algo con SLA corporativo.
