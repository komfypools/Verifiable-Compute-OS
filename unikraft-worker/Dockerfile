FROM alpine:3.21 AS build
RUN apk add --no-cache build-base
WORKDIR /src
COPY worker.c .
RUN cc -Os -static -Wall -Wextra -Werror -o /vcos-worker worker.c

FROM scratch
COPY --from=build /vcos-worker /vcos-worker
