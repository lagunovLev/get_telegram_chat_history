FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the script
COPY main.py .

# Create a directory for session data
RUN mkdir -p /app/data

# Run the script
# We use CMD to allow overriding, but simple usage is just python main.py
CMD ["python", "main.py"]
