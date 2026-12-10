# Timer service

Timer uses fixed topic partitions, but by default, only one partition is created. To create multiple partitions, you need to do it manually:
```sh
docker exec -it dus-kafka-1 /bin/bash
cd ~/kafka_2.13-4.3.1
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe
bin/kafka-topics.sh --bootstrap-server localhost:9092 --topic timer_create --alter --partitions 2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --topic timer_delete --alter --partitions 2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe
```
Look at backend logs to verify that multiple Kafka partitions are used.