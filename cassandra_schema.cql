CREATE KEYSPACE IF NOT EXISTS weather_monitoring
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 1
};
USE weather_monitoring;
CREATE TABLE IF NOT EXISTS historical_weather (
    location TEXT,
    observation_time TIMESTAMP,
    temperature DOUBLE,
    humidity DOUBLE,
    wind_speed DOUBLE,
    PRIMARY KEY (location, observation_time)
)
WITH CLUSTERING ORDER BY (observation_time DESC);
