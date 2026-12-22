# Sourced by the postgres image only when the data volume is empty.
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -v ON_ERROR_STOP=1 <<'SQL'
\getenv app_password DESK_PASSWORD
CREATE ROLE desk LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_password';
ALTER DATABASE desk OWNER TO desk;
SQL
