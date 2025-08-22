FROM python:3.12-slim
WORKDIR /rakomqtt
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY src/ .
CMD [ "python", "-u", "./main.py" ]
