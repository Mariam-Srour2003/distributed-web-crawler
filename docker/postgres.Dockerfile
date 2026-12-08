# PostgreSQL 16 with pgvector (Phase 2, decisions D-079 and D-086).
#
# Built on the same postgres:16-alpine image the stack used before, so an
# existing data volume keeps its collation and needs no reindex. pgvector
# is compiled in a throwaway stage; the final image only gains its files
# (under 1 MB).

ARG PG_IMAGE=postgres:16-alpine

FROM ${PG_IMAGE} AS build
ARG PGVECTOR_VERSION=0.8.7
# The SHA-256 of that release's source archive: the build stops if GitHub
# ever serves a different file. Change both lines together.
ARG PGVECTOR_SHA256=cac0b10c360f05b2d521200105ba3697e773d4cd3731f5a915a7e37ebe0bea85
RUN apk add --no-cache gcc make musl-dev \
 && wget -q -O /tmp/pgvector.tar.gz \
      "https://github.com/pgvector/pgvector/archive/refs/tags/v${PGVECTOR_VERSION}.tar.gz" \
 && echo "${PGVECTOR_SHA256}  /tmp/pgvector.tar.gz" | sha256sum -c - \
 && mkdir /tmp/pgvector \
 && tar -xzf /tmp/pgvector.tar.gz -C /tmp/pgvector --strip-components=1 \
 && cd /tmp/pgvector \
 # OPTFLAGS="": no -march=native, so the image runs on any x86-64 CPU.
 # with_llvm=no: no JIT bitcode, so clang and llvm are not needed.
 && make OPTFLAGS="" with_llvm=no \
 && make install with_llvm=no DESTDIR=/out

FROM ${PG_IMAGE}
COPY --from=build /out/usr/local/ /usr/local/
