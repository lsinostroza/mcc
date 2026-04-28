FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# ----------------------------------------------------
# 1. Dependencias base del sistema
# ----------------------------------------------------
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    unixodbc \
    unixodbc-dev \
    g++ \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ----------------------------------------------------
# 2. Microsoft ODBC Driver 17 (SIN apt-key)
# Compatible con SQL Server 2008 R2
# ----------------------------------------------------
RUN curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
    | gpg --dearmor \
    | tee /usr/share/keyrings/microsoft-prod.gpg > /dev/null

RUN echo "deb [signed-by=/usr/share/keyrings/microsoft-prod.gpg] \
    https://packages.microsoft.com/ubuntu/20.04/prod focal main" \
    > /etc/apt/sources.list.d/mssql-release.list

RUN apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql17 \
    && rm -rf /var/lib/apt/lists/*

   
# ----------------------------------------------------
# 3. SAP HANA Client (SE MANTIENE)
# ----------------------------------------------------
COPY ./drivers/hanaclient-latest-linux-x64.tar.gz /tmp/

RUN mkdir -p /tmp/hdbclient \
    && tar -xzf /tmp/hanaclient-latest-linux-x64.tar.gz \
       -C /tmp/hdbclient --strip-components=1 \
    && /tmp/hdbclient/hdbinst --silent -a client --path=/usr/sap/hdbclient \
    && rm -rf /tmp/hdbclient*

ENV DIR_LIBRARY="/usr/sap/hdbclient"
ENV LD_LIBRARY_PATH="/usr/sap/hdbclient:$LD_LIBRARY_PATH"


# Configuración para compatibilidad con SQL Server 2008 R2 (TLS 1.0 / Cifrados antiguos)
# Habilitar protocolos antiguos y bajar la seguridad de OpenSSL para SQL 2008 R2
# Configuración definitiva para SQL Server 2008 R2 (TLS 1.0)
# ----------------------------------------------------
# Configuración de OpenSSL para SQL Server 2008 R2
# ----------------------------------------------------
RUN sed -i 's/MinProtocol = TLSv1.2/MinProtocol = TLSv1/g' /etc/ssl/openssl.cnf && \
    sed -i 's/CipherString = DEFAULT@SECLEVEL=2/CipherString = DEFAULT@SECLEVEL=0/g' /etc/ssl/openssl.cnf && \
    sed -i 's/providers = default_sect/providers = provider_sect/g' /etc/ssl/openssl.cnf && \
    printf "\n[provider_sect]\ndefault = default_sect\nlegacy = legacy_sect\n\n[default_sect]\nactivate = 1\n\n[legacy_sect]\nactivate = 1\n" >> /etc/ssl/openssl.cnf


# 4. Dependencias Python
# ----------------------------------------------------
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ----------------------------------------------------
# 5. Aplicación
# ----------------------------------------------------
COPY . .
EXPOSE 5004

CMD ["python", "servermcc.py"]

