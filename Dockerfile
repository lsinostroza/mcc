# Usamos Python 3.14-slim (ligero y moderno)
FROM python:3.14-slim

# Evitar prompts de instalación y configurar entorno
ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# 1. Instalar dependencias base del sistema
RUN apt-get update && apt-get install -y \
    curl gnupg2 procps unixodbc unixodbc-dev g++ \
    && rm -rf /var/lib/apt/lists/*

# 2. Driver SQL Server (Microsoft ODBC 18) - Método Moderno
RUN curl https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-archive-keyring.gpg \
    && echo "deb [arch=amd64,arm64,armhf signed-by=/usr/share/keyrings/microsoft-archive-keyring.gpg] https://packages.microsoft.com/debian/11/prod bullseye main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18

# 3. Driver SAP HANA (Asumiendo que tienes el cliente en tu carpeta 'drivers/')
COPY ./drivers/hanaclient-latest-linux-x64.tar.gz /tmp/
RUN mkdir -p /tmp/hdbclient \
    && tar -xvzf /tmp/hanaclient-latest-linux-x64.tar.gz -C /tmp/hdbclient --strip-components=1 \
    && /tmp/hdbclient/hdbinst --silent -a client --path=/usr/sap/hdbclient \
    && rm -rf /tmp/hdbclient*

# Configurar variables de entorno para que Python encuentre el driver de HANA
ENV DIR_LIBRARY="/usr/sap/hdbclient"
ENV LD_LIBRARY_PATH="/usr/sap/hdbclient:$LD_LIBRARY_PATH"
    
# 4. Instalar librerías de Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copiar código y ejecutar
COPY . .
EXPOSE 5004
CMD ["python", "servermcc.py"]