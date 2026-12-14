#!/usr/bin/env bash
set +x
set -euo pipefail
umask 077
ulimit -c 0
unset url key again DOCKER_CONTEXT
docker_local=(docker -H unix:///var/run/docker.sock)
container=''
temporary_ip=0
stage='preparação'
cleanup() {
    local status=$?
    if (( temporary_ip )); then echo 'Remova a regra temporária de IP no Render.' >&2; fi
    if [[ -n $container ]]; then
        "${docker_local[@]}" rm -f "$container" >/dev/null || echo 'Confira a limpeza do contêiner.' >&2
    fi
    if (( status )); then echo "Falha: $stage. Não publique." >&2; fi
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP

crypt() {
    gpg --no-options --batch --no-symkey-cache --pinentry-mode loopback --passphrase-fd 3 \
        "$@" 3<<<"$key" 2>/dev/null
}
local_pg() { "${docker_local[@]}" exec -i "$container" "$@"; }
sql() { local_pg psql -XAt -U postgres -d postgres -v ON_ERROR_STOP=1 -c "$1"; }
dump() {
    if [[ $mode == --test ]]; then
        local_pg pg_dump -U postgres -Fc postgres
    else
        # Só aceita a URL externa direta, sem parâmetros de conexão arbitrários.
        unset PGSERVICE PGHOSTADDR
        PGUSER=${BASH_REMATCH[2]} PGPASSWORD=${BASH_REMATCH[3]} PGHOST=${BASH_REMATCH[4]} \
            PGPORT=5432 PGDATABASE=${BASH_REMATCH[6]} PGSSLMODE=verify-full PGSSLROOTCERT=system \
            PGCONNECT_TIMEOUT=15 PGOPTIONS='-c default_transaction_read_only=on' pg_dump -w -Fc
    fi
}

mode=${1:-backup}
if [[ $mode == --test ]]; then
    dir=$(mktemp -d)
    key='apenas teste local sintético'
else
    [[ $# == 0 && -t 0 && -t 2 ]] || { echo 'Execute sem argumentos no terminal local.'; exit 1; }
    [[ $(pg_dump --version) == *' 18.'* ]]
    mkdir -p "$HOME/Backups/netneuro"
    dir=$(mktemp -d "$HOME/Backups/netneuro/$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
fi
cd "$dir"
mkdir -p -m 700 "$HOME/.gnupg"
stage='PostgreSQL 18 local'
container=$("${docker_local[@]}" run -d --rm --network none --log-driver none \
    --tmpfs /var/lib/postgresql:rw,size=2g -e POSTGRES_HOST_AUTH_METHOD=trust \
    postgres:18-alpine postgres -c listen_addresses='')
for i in {1..60}; do
    if local_pg sh -c 'test "$(cat /proc/1/comm)" = postgres && pg_isready -U postgres' >/dev/null; then break; fi
    sleep 1
done
[[ $(sql 'SHOW server_version') == 18.* ]]
if [[ $mode == --test ]]; then
    sql 'CREATE TABLE django_migrations(id integer PRIMARY KEY); INSERT INTO django_migrations VALUES (1)' >/dev/null
else
    stage='senha (mínimo de 16 caracteres, repetida corretamente)'
    echo 'Guarde a senha do backup em um gerenciador separado.'
    IFS= read -rsp 'Nova senha do backup: ' key; echo
    IFS= read -rsp 'Confirme: ' again; echo
    [[ ${#key} -ge 16 && $key == "$again" ]]
    unset again
    stage='URL externa do Render'
    temporary_ip=1
    echo 'No Render, abra bd-netneuro e permita temporariamente apenas seu IP público (/32).'
    IFS= read -rsp 'Cole External Database URL (oculta): ' url; echo
    [[ $url =~ ^postgres(ql)?://([A-Za-z0-9_-]+):([A-Za-z0-9._~-]+)@(dpg-[a-z0-9-]+\.[a-z0-9-]+-postgres\.render\.com)(:5432)?/([A-Za-z0-9_-]+)(\?sslmode=require)?$ ]]
fi
stage='cópia criptografada (confira IP, URL e TLS)'
echo 'Copiando e criptografando...'
dump 2>/dev/null | crypt --cipher-algo AES256 --symmetric --output database.partial
unset url
[[ x =~ x ]]
mv database.partial database.dump.gpg
if [[ $mode == --test ]]; then
    if key=errada crypt --decrypt database.dump.gpg >/dev/null; then exit 1; fi
    local_pg createdb -U postgres restore_test
else
    echo "Cópia em $dir. Remova agora a regra temporária no Render."
    read -rp 'Pressione Enter após remover a regra. '
    temporary_ip=0
    local_pg createdb -U postgres restore_test
fi
stage='restauração isolada'
echo 'Restaurando em PostgreSQL 18 descartável...'
crypt --decrypt database.dump.gpg | local_pg pg_restore -U postgres -d restore_test \
    --exit-on-error --no-owner --no-acl >/dev/null 2>&1
unset key
stage='validação das migrações Django'
[[ $(local_pg psql -XAt -U postgres -d restore_test -c 'SELECT EXISTS (SELECT 1 FROM public.django_migrations)' 2>/dev/null) == t ]]
stage='limpeza local'
"${docker_local[@]}" rm -f "$container" >/dev/null
container=''
if [[ $mode == --test ]]; then
    rm database.dump.gpg
    rmdir "$dir"
    echo 'Teste sintético aprovado (incluindo rejeição de senha incorreta).'
else
    hash=$(sha256sum database.dump.gpg)
    printf '{"database_restore":"PASS","postgres":18,"sha256":"%s","bytes":%s}\n' \
        "${hash%% *}" "$(stat -c %s database.dump.gpg)" > verification.json
    echo 'BACKUP E RESTAURAÇÃO OK'
fi
