FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    alsa-utils \
    alsa-base \
    pulseaudio \
    libsndfile1 \
    ffmpeg \
    libopencv-dev \
    python3-opencv \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Run the main pipeline
CMD ["python", "main_pipeline.py"]
