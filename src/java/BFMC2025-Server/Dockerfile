  FROM gradle:8.8-jdk21 AS builder
  WORKDIR /workspace
  COPY . .
  RUN gradle --no-daemon clean build -x test
  
  FROM eclipse-temurin:21-jre
  ENV LANG C.UTF-8
  COPY --from=builder /workspace/bfmc-server/build/libs/bfmc-server.jar bfmc-server.jar
  EXPOSE 8080
  ENTRYPOINT ["java", "-jar", "bfmc-server.jar"]
  