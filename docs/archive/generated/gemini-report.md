# Gemini Code Report: Rako MQTT Bridge

## 1. Project Overview

This project, the **Rako MQTT Bridge**, is a Python-based application that integrates Rako lighting systems with Home Assistant using the MQTT protocol. It is designed for dual-mode deployment, meaning it can run as a Home Assistant Add-on or as a standalone Docker container. The bridge provides a seamless connection, allowing users to control their Rako devices (lights, blinds, etc.) through Home Assistant and keep their states synchronized.

The application is built with a focus on reliability and flexibility, featuring real-time bidirectional communication, automatic device discovery, and support for a wide range of Rako devices and scenes.

## 2. Key Features

- **Dual-Mode Deployment**: Can be deployed as a Home Assistant Add-on or a standalone Docker container.
- **Home Assistant Integration**: Full integration with Home Assistant, including auto-discovery of Rako devices.
- **Complete Rako Device Support**: Supports lights, switches, blinds, curtains, and sliders.
- **Scene Management**: Allows for full control of Rako scenes with custom fade rates.
- **Real-time Communication**: Bidirectional synchronization between Rako and Home Assistant.
- **Multiple Protocol Support**: Uses UDP for primary communication with a Telnet fallback for reliability, and HTTP for configuration.
- **Configuration Flexibility**: Can be configured via a UI in Home Assistant or through environment variables in Docker.
- **Robust and Resilient**: Features automatic reconnection, error handling, and health monitoring.

## 3. Architecture

The application is built on a **dual-mode Python asyncio architecture**. This allows a single codebase to support two different deployment models.

- **Home Assistant Add-on Mode**: In this mode, the application is managed by the Home Assistant Supervisor. Configuration is handled through the Home Assistant UI, and the bridge automatically discovers and integrates with the Home Assistant MQTT service.

- **Standalone Docker Mode**: In this mode, the application runs in a standard Docker container. Configuration is provided through environment variables, following the `volvo2mqtt` pattern (e.g., `CONF_mqtt=@json '{...}'`). This mode offers flexibility for users who are not using Home Assistant or prefer a separate containerized setup.

The core of the application is an `asyncio`-based bridge that manages communication between the Rako bridge and the MQTT broker. It handles message parsing, command translation, state management, and device discovery.

## 4. Technologies Used

- **Programming Language**: Python 3.12+
- **Core Framework**: `asyncio` for asynchronous I/O.
- **Key Libraries**:
    - `paho-mqtt`: For MQTT communication.
    - `aiohttp`: For asynchronous HTTP requests.
    - `marshmallow`: For object serialization/deserialization.
    - `xmltodict`: For parsing XML data from the Rako bridge.
- **Containerization**: Docker, with a provided `Dockerfile` and `docker-compose.yaml`.
- **CI/CD**: GitHub Actions for release and testing workflows.

## 5. Configuration

The application's configuration is managed by a `ConfigManager` that automatically detects the deployment mode.

- **Home Assistant Add-on**: Configuration is read from `/data/options.json`, which is populated by the Home Assistant Supervisor based on user input in the add-on's configuration UI.

- **Standalone Docker**: Configuration is provided via environment variables. The naming convention for these variables is `CONF_<parameter>`, and JSON-formatted strings can be used for complex configurations (e.g., `CONF_mqtt=@json '{"broker": "..."}'`).

## 6. How to Run

The project can be run as a standalone application using Docker and Docker Compose.

1.  **Prerequisites**:
    - Docker and Docker Compose installed.
    - A running MQTT broker.
    - A Rako bridge on the same network.

2.  **`docker-compose.yaml`**:
    The provided `docker-compose.yaml` file is the recommended way to run the application in standalone mode. It uses environment variables for configuration.

    ```yaml
    version: "3.8"

    services:
      rakomqtt_bridge:
        image: rakomqtt
        container_name: rakomqtt
        build:
          context: .
          dockerfile: Dockerfile
        restart: unless-stopped
        environment:
          - CONF_debug=false
          - CONF_defaultFadeRate=medium
          - CONF_mqtt=@json {"broker":"your_mqtt_broker_ip","port":1883,"username":"your_user","password":"your_password"}
          - CONF_rakoData=@json {"bridge_host":"your_rako_bridge_ip"}
        network_mode: "host"
    ```

3.  **Running the container**:
    - Create a `.env` file in the same directory as `docker-compose.yaml` to store your configuration, or replace the variables directly in the file.
    - Run the command: `docker-compose up -d`

## 7. Source Code Structure

The project's source code is organized as follows:

-   `src/main.py`: The main entry point for the application. It handles initialization, configuration loading, and starting the bridge.
-   `src/rako_mqtt_bridge/`: This directory contains the core logic of the application.
    -   `bridge.py`: The main `RakoMQTTBridge` class that orchestrates the communication between Rako and MQTT.
    -   `config.py`: The `ConfigManager` for handling configuration from different sources.
    -   `RakoBridge.py`: Handles the specifics of the Rako protocol (UDP, Telnet, HTTP).
    -   `discovery.py`: Manages Home Assistant auto-discovery.
    -   `model.py`: Defines the data models for configuration and Rako devices.
-   `Dockerfile` and `docker-compose.yaml`: Define the Docker container and its configuration for standalone deployment.
-   `requirements.txt`: Lists the Python dependencies for the project.
-   `docs/`: Contains extensive documentation about the project, including user guides, technical architecture, and development resources.
-   `test/`: Contains unit and integration tests for the application.
