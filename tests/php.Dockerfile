# PHP for tests/test_export_settings.py, when PHP isn't installed: the version
# production runs, with the database drivers the export script uses.
FROM php:8.4-cli
RUN docker-php-ext-install pdo_mysql
