# PostgreSQL 16 with pgvector (Phase 2, decision D-081).
#
# Built on the same postgres:16-alpine image the stack already uses, so an
# existing data volume keeps its collation and needs no reindex. pgvector
# is compiled in a throwaway stage; the final image only gains its files
# (under 1 MB). Not used by docker-compose.yml yet: switching lr-dev to it
# is Mariam's decision, after the spike's evidence.

ARG PG_IMAGE=postgres:16-alpine

FROM ${PG_IMAGE} AS build
ARG PGVECTOR_VERSION=0.8.7
RUN apk add --no-cache gcc make musl-dev \
 && wget -q -O /tmp/pgvector.tar.gz \
      "https://github.com/pgvector/pgvector/archive/refs/tags/v${PGVECTOR_VERSION}.tar.gz" \
 && mkdir /tmp/pgvector \
 && tar -xzf /tmp/pgvector.tar.gz -C /tmp/pgvector --strip-components=1 \
 && cd /tmp/pgvector \
 # OPTFLAGS="": no -march=native, so the image runs on any x86-64 CPU.
 # with_llvm=no: no JIT bitcode, so clang and llvm are not needed.
 && make OPTFLAGS="" with_llvm=no \
 && make install with_llvm=no DESTDIR=/out

FROM ${PG_IMAGE}
COPY --from=build /out/usr/local/ /usr/local/
