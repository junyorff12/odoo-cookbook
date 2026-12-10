FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /opt/odoo

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        fonts-dejavu-core \
        fonts-noto-core \
        libffi-dev \
        libfribidi-dev \
        libharfbuzz-dev \
        libjpeg62-turbo-dev \
        liblcms2-dev \
        libldap2-dev \
        libmagic1 \
        libopenjp2-7-dev \
        libpq-dev \
        libssl-dev \
        libtiff5-dev \
        libusb-1.0-0 \
        libwebp-dev \
        libxml2-dev \
        libxslt1-dev \
        libsasl2-dev \
        node-less \
        npm \
        wkhtmltopdf \
        zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

RUN npm install --global rtlcss

COPY requirements.txt setup.py ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --system --create-home --uid 10001 odoo \
    && mkdir -p /var/lib/odoo \
    && chown -R odoo:odoo /var/lib/odoo

USER odoo

EXPOSE 8069 8072

CMD ["python3", "odoo-bin"]
