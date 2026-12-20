FROM nodered/node-red:latest

# Installation des modules nécessaires : Dashboard 2.0, PostgreSQL et bcryptjs (sécurité)
RUN npm install --unsafe-perm --no-update-notifier --no-fund \
    @flowfuse/node-red-dashboard \
    node-red-contrib-postgresql \
    bcryptjs