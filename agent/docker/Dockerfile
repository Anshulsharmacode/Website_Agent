FROM node:20-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    wget \
    nano \
    vim \
    procps \
    lsof \
    net-tools \
    python3 \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install create-next-app globally
RUN npm install -g create-next-app@latest

# Pre-download dependencies to a cache layer to speed up init
WORKDIR /opt/template
RUN npx create-next-app@latest . --use-npm --yes --no-git --no-eslint --src-dir

# Set working directory back to workspace
WORKDIR /workspace

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["bash"]