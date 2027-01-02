FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 HOME=/state
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-pip ffmpeg transmission-daemon ca-certificates util-linux && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-cast.txt .
RUN python3 -m pip install --no-cache-dir -r requirements-cast.txt
RUN useradd -u 1000 -M sonic && mkdir -p /state /tx /media/downloads /empty /media/music /media/audiobooks && mkdir -p /media/library && chown sonic:sonic /media/music /media/audiobooks /media/library /state /tx /media/downloads
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*
COPY . .
RUN chmod -R a+rX /app
USER 1000:1000
CMD ["python3","start.py"]
