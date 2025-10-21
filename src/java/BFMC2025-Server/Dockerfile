  FROM openjdk:21-slim

  ENV LANG C.UTF-8

  ADD bfmc-server/build/libs/bfmc-server.jar bfmc-server.jar

  ENTRYPOINT ["java", "-jar", "bfmc-server.jar"]

  EXPOSE 8080