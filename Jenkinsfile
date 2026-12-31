pipeline {
    agent {
        label 'deployment'
    }

    options {
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        timeout(time: 12, unit: 'MINUTES')
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        GITHUB_API = 'https://api.github.com/repos/norayrlavandyan/grigoryansflowers'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm

                script {
                    env.RELEASE_SHA = sh(
                        script: 'git rev-parse HEAD',
                        returnStdout: true
                    ).trim()
                }

                echo "Release commit: ${env.RELEASE_SHA}"
            }
        }

        stage('Verify CI') {
            steps {
                sh '''
                    set -eu

                    for attempt in $(seq 1 20); do
                        response=$(curl -fsS --max-time 30 \
                            --get "$GITHUB_API/actions/workflows/ci.yml/runs" \
                            --data-urlencode "branch=main" \
                            --data-urlencode "event=push" \
                            --data-urlencode "head_sha=$RELEASE_SHA" \
                            --data-urlencode "per_page=1")

                        status=$(printf '%s' "$response" | \
                            jq -r '.workflow_runs[0].status // "not_found"')

                        conclusion=$(printf '%s' "$response" | \
                            jq -r '.workflow_runs[0].conclusion // "pending"')

                        echo "CI status: $status, conclusion: $conclusion"

                        if [ "$status" = "completed" ]; then
                            if [ "$conclusion" != "success" ]; then
                                echo "CI failed. Deployment stopped."
                                exit 1
                            fi

                            run_id=$(printf '%s' "$response" | \
                                jq -er '.workflow_runs[0].id')

                            jobs=$(curl -fsS --max-time 30 \
                                "$GITHUB_API/actions/runs/$run_id/jobs?filter=latest")

                            printf '%s' "$jobs" | jq -e \
                                'any(.jobs[]; .name == "Publish Docker image to GHCR" and .conclusion == "success")' \
                                > /dev/null

                            echo "CI and image publishing succeeded."
                            exit 0
                        fi

                        sleep 20
                    done

                    echo "Timed out waiting for CI."
                    exit 1

               '''
            }
        }
        stage('Resolve Image') {
            steps {
                script {
                    env.RELEASE_IMAGE = sh(
                        script: 'sh jenkins/scripts/resolve-image.sh "$RELEASE_SHA"',
                        returnStdout: true
                    ).trim()
                }

                echo "Verified image: ${env.RELEASE_IMAGE}"

                writeFile(
                    file: 'release-image.txt',
                    text: "${env.RELEASE_IMAGE}\n"
                )

                archiveArtifacts(
                    artifacts: 'release-image.txt',
                    fingerprint: true
                )
            }
        }

        stage('Deploy to Staging') {
            steps {
                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'flowers-staging-ssh',
                        keyFileVariable: 'SSH_KEY',
                        usernameVariable: 'SSH_USER'
                    ),
                    file(
                        credentialsId: 'flowers-staging-host-key',
                        variable: 'KNOWN_HOSTS'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu

                        echo "Deploying: $RELEASE_IMAGE"

                        ssh -T \
                            -i "$SSH_KEY" \
                            -o IdentitiesOnly=yes \
                            -o BatchMode=yes \
                            -o StrictHostKeyChecking=yes \
                            -o HostKeyAlias=flowers-staging-server \
                            -o UserKnownHostsFile="$KNOWN_HOSTS" \
                            -o ConnectTimeout=10 \
                            -o ServerAliveInterval=15 \
                            -o ServerAliveCountMax=3 \
                            "$SSH_USER@$FLOWERS_STAGING_HOST" \
                            "$RELEASE_IMAGE"
                    '''
                }
            }
        }
    }
}
