# Deployment

## Recommended first deployment

Run the complete Compose stack on one Linux VM, such as an Amazon EC2 instance with persistent EBS storage. This preserves MongoDB, Apache Cassandra, and Streamlit without changing the database drivers. A single VM is suitable for a private demonstration and has one failure domain. Arrange database-aware backups and test restores before relying on the stack for durable operation. [Docker Compose on a single server](https://docs.docker.com/compose/how-tos/production/) · [Amazon EBS backup guidance](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-snapshots.html)

On the VM, install Docker Engine and Compose, clone the repository, and run:

```sh
docker compose -f compose.deploy.yml config --quiet
docker compose -f compose.deploy.yml up -d --build
docker compose -f compose.deploy.yml ps -a
curl -fsS http://127.0.0.1:8501/_stcore/health
```

The deployment has its own Compose project and named volumes. It starts with empty data volumes. MongoDB and Cassandra stay on an internal Docker network. The schema initializer waits for Cassandra, applies the checked-in CQL, and exits. Streamlit waits for that initializer and MongoDB, and it can reach Open-Meteo through its outbound network. The VM publishes only Streamlit and binds it to loopback. The sample stack relies on host and network isolation for database access.

For a private demo, open a tunnel from your own computer and visit `http://127.0.0.1:8501`:

```sh
ssh -N -L 8501:127.0.0.1:8501 user@your-vm
```

If you put the dashboard on the web, use an authenticated HTTPS reverse proxy with WebSocket support and restrict access to trusted users. The ingestion form can write to both databases. Keep database ports private. Keep credentials in the hosting platform's secret store. Backups or migration from the local databases are separate from deploying the code.

| Setting | Local default | Deployment value |
|---|---|---|
| `MONGO_URL` | `mongodb://localhost:27019/` | `mongodb://mongodb:27017/` |
| `CASSANDRA_HOST` | `127.0.0.1` | `cassandra` |
| `CASSANDRA_PORT` | `9044` | `9042` |
| `DASHBOARD_PORT` | 8502 in the README launch command | `8501` on the VM loopback interface |

## Managed alternatives

| Option | What it would take |
|---|---|
| Streamlit on a VM or container host with **MongoDB Atlas** and **self-managed Apache Cassandra** | Set the Atlas connection URI through the secret store. Keep Cassandra private and update its driver configuration if the remote deployment requires authentication or TLS. This preserves Apache Cassandra itself. [Atlas connection guidance](https://www.mongodb.com/docs/atlas/connect-to-database-deployment/) |
| **Streamlit Community Cloud**, **MongoDB Atlas**, and **Astra DB with CQL** | Community Cloud hosts the Streamlit app. Atlas hosts MongoDB. Astra provides managed Cassandra-backed CQL. This requires a Cassandra connection change for the Secure Connect Bundle and token, managed schema setup, and a check of host egress against database access controls. [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app) · [Streamlit secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management) · [Astra Python driver](https://docs.datastax.com/en/astra-db-classic/drivers/python-driver.html) |

Cloud deployment and migration require a configured host and account. See [verification results](test-results.md) for the checks run on this project.

## Build networks with HTTPS inspection

If your approved network presents an internal CA to PyPI, provide your organization's approved PEM CA bundle as a BuildKit secret. This keeps certificate verification enabled and keeps the bundle out of the image and repository.

```sh
docker build --secret id=pip_ca,src=/path/to/approved-ca-bundle.pem \
  -t weather-analytics-pipeline-dashboard .
```

The build secret applies only to package installation. A container running on an HTTPS-inspecting network also needs that environment's approved runtime trust configuration for Open-Meteo.
