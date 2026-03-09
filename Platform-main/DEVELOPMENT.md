DEVELOPMENT
===

## 1. Requirements

- NodeJS 20.x or Bun
- Anaconda: [https://www.anaconda.com/download](https://www.anaconda.com/download)
- PostgreSQL Server: [https://www.postgresql.org/](https://www.postgresql.org/)
- DBeaver: [https://dbeaver.io/download/](https://dbeaver.io/download/)

## 2. Setup

### a. Create environment

Open Anaconda Navigator and create a new environment. Then open terminal and activate new environment.

> Reference: [Activating an environment](https://conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html#activating-an-environment)

Change working directory to the project directory, run following command to prepare environment:

```shell
pip install -e .
pip install -r deploy/requirements.txt
```

### b. Prepare database

Using DBeaver to create a new database. Then, open the terminal with the project environment was activated (Anaconda). Run command:

```shell
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> python aixblock_labeltool/manage.py migrate
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> python aixblock_labeltool/manage.py createsuperuser
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> python aixblock_labeltool/manage.py create_organization "Organization name"
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> python aixblock_labeltool/manage.py seed_templates
```

Swith back to DBeaver, open the `organization` table, then insert a new row with following information:

- `title`: `Default`
- `created_at`: `2024-02-27 13:35:44.000 +0700`
- `updated_at`: `2024-02-27 13:35:44.000 +0700`
- `created_by_id`: Using the ID of new user in the `htx_user` table
- `token`: `<any value>`
- `team_id`: `<any value>`
- `status`: `actived`

Open the `organizations_organizationmember` table, insert a new row:

- `created_at`: `2024-02-27 13:35:44.000 +0700`
- `updated_at`: `2024-02-27 13:35:44.000 +0700`
- `organization_id`: Using the ID of the new organization created above.
- `user_id`: Using the same value with the column `created_by_id` above.
- `is_admin`: `true` (checked)

### c. Frontend

Change working directory to directory `frontend`, and install all dependencies:

```shell
# Using NPM
npm install
npm run build
```

Change working directory to directory `general-editor`, then install all dependencies and build:

```shell
npm install --legacy-peer-deps
npm run build:module
```

Change working directory to directory `react-image-annotate`, then install all dependencies and build:

```shell
npm install --legacy-peer-deps
npm run build
```

Change working directory to directory `three-dimensional-editor`, then install all dependencies and build:

```shell
npm install
npm run build
```

Change working directory to directory `tool-llm-editor`, then install all dependencies and build:

```shell
npm install --legacy-peer-deps
npm run build
```

## 3. Run

### ✅ Manual Run

Open the terminal at the root of the project (after activating the Anaconda environment), then run:
```bash
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> python aixblock_labeltool/manage.py runserver
```

Open another terminal at the root directory, run:
```bash
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> AXB_PUBLIC_PORT=<port> HOST=<host> python aixblock_labeltool/manage.py worker --rate_limit=0
```
Example:
```bash
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> AXB_PUBLIC_PORT=8080 HOST=http://127.0.0.1:8080 python aixblock_labeltool/manage.py worker --rate_limit=0
```

Open another terminal inside the `frontend` directory and run:
```bash
# Using NPM
npm start
# Using Yarn
yarn start
# Using Bun
bun start
```

---

### 🚀 Run with PM2 (Recommended for stable production/dev environments)

> 💡 Make sure PM2 is installed:
```bash
npm install -g pm2
```

**Run Backend with PM2 (General Example):**
```bash
# Set environment variables and start the backend
POSTGRES_USER=<user> POSTGRES_PASSWORD=<password> POSTGRES_NAME=<database> \
pm2 start <path/to/manage.py> \
  --name <backend_name> \
  --interpreter <path/to/python_interpreter> \
  -- runserver
```

**Run Frontend with PM2 (General Example):**
```bash
# Change to the frontend directory and start with PM2
cd <path/to/frontend>
pm2 start npm --name <frontend_name> -- start
```

---

#### PM2 Run Examples

**Example 1: Backend Run**
```bash
POSTGRES_USER=postgres POSTGRES_PASSWORD=postgres POSTGRES_NAME=dev \
pm2 start aixblock_labeltool/manage.py \
  --name backend \
  --interpreter /Users/phutq/miniconda3/envs/platform/bin/python \
  -- runserver
```

**Example 2: Frontend Run**
```bash
cd frontend
pm2 start npm --name frontend -- start
```



Open the application on your browser at address: [http://127.0.0.1:8080](http://127.0.0.1:8080).

### 4. Editor development

#### a. React Image Annotate

Run the server via `runserver` command.

```shell
POSTGRES_USER=<usr> POSTGRES_PASSWORD=<pwd> POSTGRES_NAME=<db> python aixblock_labeltool/manage.py runserver
```

Change working directory to `react-annotate-editor`, then run `npm start`.

Access the development UI via URL: `http://127.0.0.1:8080/ria/index.html` (don't use the once provided by the `start` command).


### Install for local development

You can run the latest Label Studio version locally without installing the package with pip. 

```bash
# Install all package dependencies
pip install -e .
# Run database migrations
python aixblock_labeltool/manage.py migrate
# Start the server in development mode at http://localhost:8080
python aixblock_labeltool/manage.py runserver
# Run worker to process background jobs
python aixblock_labeltool/manage.py worker
```

## Installation using Bun

### 1. Install Bun by running the following command:

#### Linux
```bash
$ curl -fsSL https://bun.sh/install | bash
```

#### Windown 
```bash
> powershell -c "irm bun.sh/install.ps1 | iex"
```
### 2. Run install and build

```bash
# build all
$ make bun-build # build frontend, general-editor, react-image-annotate, tool-llm-editor, three-dimensional-editor with BUN

# Build frontend
$ make frontend-bun 
# Build general-editor
$ make general-editor-bun 
# Build react-image-annotate
$ make react-image-annotate-bun 
# Build tool-llm-editor
$ make tool-llm-editor-bun 
# Build three-dimensional-editor
$ make three-dimensional-editor-bun
```

## Seed Data
```bash 
# create super user
python aixblock_labeltool/manage.py createsuperuser --email admin@wow-ai.com
# create Organization and add Organization for superuser
python aixblock_labeltool/manage.py create_organization "Organization name"  # options --created_by_id 1 --token "unique_token" --team_id 1 --status "actived"
# run seed
python aixblock_labeltool/manage.py seed_templates  # run all seed and run with arguments --models --computes --annotation_templates --catalog_compute --catalog_model  --service_installation
```


# Configs centrifuge server
```json
{
  "token_hmac_secret_key": "token hmac secret key",
  "admin_password": "admin password",
  "admin_secret": "admin secret",
  "api_key": "api key",
  "allowed_origins": ["*"],
  "admin": true,
  "uni_http_stream": true,
  "http_stream": true,
  "allow_subscribe_for_client": true,
  "history_size": 10,
  "history_ttl": "300s",
  "force_push_join_leave": true,
  "allow_publish_for_subscriber": true,
  "allow_presence_for_subscriber": true,
  "allow_history_for_subscriber": true,
  "namespaces": [
    {
      "name": "training_logs",
      "history_size": 10,
      "history_ttl": "300s",
      "presence": true,
      "join_leave": true,
      "force_push_join_leave": true,
      "allow_publish_for_subscriber": true,
      "allow_presence_for_subscriber": true,
      "allow_history_for_subscriber": true
    }
  ]
}
```

# Jenkins server

## Add Credentials

### ID: jenkins-server (user jenkins for server)
- Go to ssh server create new user: 
```sh
$ sudo adduser jenkins
```
```sh
$ sudo usermod -aG sudo jenkins
```
- Install Java for user jenkins
```
sudo apt install openjdk-17-jdk

```
- install docker buildx from server
```
mkdir -p .docker/cli-plugins
curl -L https://github.com/docker/buildx/releases/download/v0.6.3/buildx-v0.6.3.linux-amd64 -o /home/aixblock_jenkins/.docker/cli-plugins/docker-buildx
chmod +x /home/aixblock_jenkins/.docker/cli-plugins/docker-buildx
/home/aixblock_jenkins/.docker/cli-plugins/docker-buildx version
sudo usermod -aG docker aixblock_jenkins
sudo systemctl restart docker

```
- Login docker hub for user jenkins

- Go to Jenkins server 
```sh
add Credentials ID: jenkins-server with user password:
- user: jenkins
- password: password of jenkins
```
### Github user
- add Credentials for github user

### Docker hub user
- add Credentials for docker hub user with id: 	`jenkins-platform-wowai`
### Docker hub user
- add Credentials secret with id: `aixblock-jenkins-key` (get from same JENKINS_KEY in env)

### Install plugin Jenkins
### Create Nodes
- create nodes on jenkins with Labels: `jenkins-linux` same with label on Jenkinsfile
```sh
agent   {
            label 'jenkins-linux'
        } 
```
### Setting on Jenkins server:
- Remote root directory: `/home/jenkins`
- Labels: `jenkins-linux`
- Launch method: Select `Lanch agents via ssh`
- Host: Host for server Jenkins
- Credentials: Select Jenkins (user for jenkins server)
- Host Key Verification Strategy: Select `None verifying verification Strategy`

### New Item
- Enter Job name
- Select Pipeline
