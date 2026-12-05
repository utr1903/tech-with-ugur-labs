# The upstream Hermes Agent image, plus this lab's configuration baked in.
# Nothing is bind-mounted at runtime: the container only gets a named volume
# for its home directory.
FROM nousresearch/hermes-agent:v0.23.6@sha256:0baca7f8fc79c3cac0b06d3537e8d2e98b5ee1283f2d7d73a763d42cabfa579b

# Read-only copies; cont-init.d/00-lab-config installs the first two into
# $HERMES_HOME on every start. probe.sh is the isolation self-check.
COPY --chmod=0644 config.yaml SOUL.md /opt/lab/
COPY --chmod=0755 probe.sh /opt/lab/probe.sh
COPY --chmod=0755 cont-init.d/00-lab-config /etc/cont-init.d/00-lab-config
# COPY --chmod also applies to the /opt/lab directory it creates; make the
# directory searchable so the unprivileged hermes user can run the probe.
RUN chmod 0755 /opt/lab
