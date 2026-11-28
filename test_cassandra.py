from cassandra.cluster import Cluster
from weather_pipeline import CASSANDRA_HOST, CASSANDRA_PORT

cluster = Cluster([CASSANDRA_HOST], port=CASSANDRA_PORT)
session = None
try:
    session = cluster.connect()
    print("Cassandra connection successful!")
    print("Cluster name:", cluster.metadata.cluster_name)
finally:
    if session is not None:
        session.shutdown()
    cluster.shutdown()
