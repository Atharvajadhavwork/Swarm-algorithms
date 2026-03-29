# Robofest Pipeline - Docker Setup

This application is containerized for easy deployment across different systems.

## Prerequisites

- Docker installed ([Install Docker](https://docs.docker.com/get-docker/))
- Docker Compose installed ([Install Docker Compose](https://docs.docker.com/compose/install/))

## Running with Docker

### Option 1: Using Docker Compose (Recommended)

```bash
docker-compose up --build
```

This automatically builds the image and starts the container with proper audio setup.

### Option 2: Manual Docker Build & Run

```bash
# Build the image
docker build -t robofest-pipeline .

# Run the container with audio access
docker run -it \
  --device /dev/snd \
  -e ASR_BACKEND=vosk \
  -v /run/user/1000/pulse:/run/user/1000/pulse:ro \
  robofest-pipeline
```

## Audio Setup on Ubuntu

If audio doesn't work, try these steps:

1. **Check PulseAudio is running:**
   ```bash
   pulseaudio --check && echo "PulseAudio is running" || pulseaudio -D
   ```

2. **Grant user permission to audio devices:**
   ```bash
   sudo usermod -aG audio $USER
   # Log out and log back in
   ```

3. **For Docker Desktop on Ubuntu**, you may need to use the host audio device differently:
   ```bash
   docker run -it \
     --device /dev/snd \
     --group-add audio \
     robofest-pipeline
   ```

## Selecting ASR Backend

- Set `ASR_BACKEND=vosk` for faster, offline processing (default)
- Set `ASR_BACKEND=whisper` for more accurate results (slower)

Modify `docker-compose.yml` to change:
```yaml
environment:
  - ASR_BACKEND=vosk
```

## Logs

To view logs in real-time:
```bash
docker-compose logs -f
```

To stop the container:
```bash
docker-compose down
```

## Troubleshooting

### Microphone not detected
- Run `docker run --device /dev/snd <image>` to ensure audio device access
- Check host system: `arecord -l`

### Permission denied errors
- Add user to audio group: `sudo usermod -aG docker $USER`
- May need to restart Docker daemon

### Container exits immediately
- Check logs: `docker-compose logs`
- Ensure main_pipeline.py can find all dependencies

## Building for Distribution

To share the image:
```bash
docker build -t robofest-pipeline:latest .
docker save robofest-pipeline:latest | gzip > robofest-pipeline.tar.gz
# Share the tar.gz file, then on receiving end:
docker load < robofest-pipeline.tar.gz
```
