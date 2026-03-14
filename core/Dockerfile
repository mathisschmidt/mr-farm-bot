FROM ros:humble-ros-base

RUN apt-get update && apt-get install -y \
    python3-pip \
    ros-humble-nav2-bringup \
    ros-humble-slam-toolbox \
    ros-humble-rosbridge-server \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /robot
COPY pyproject.toml .
RUN pip3 install --no-cache-dir .

COPY nodes ./nodes/

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]