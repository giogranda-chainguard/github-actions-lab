# Vault + Chainguard + AWS ECR: no static secrets in the pipeline

![Pipeline demo](docs/demo.gif)

This repo demonstrates a GitHub Actions pipeline that builds a container image with first party code and artifacts from Chainguard sources then pushes it to AWS ECR **without any long-lived credentials stored in GitHub**. HashiCorp Vault brokers every credential, using the Chainguard secrets engine for pull tokens and the AWS secrets engine for push credentials. The end result is a container images packaged with first party code built on top of chainguard images and libraries ready to deploy in EKS. This is a sample but demonstrates a pipelines ability to prepackage images in a secure way both in terms of not leaving any credentials exposed and built with secure components. The general pattern can be platform agnostic; Vault itself facilitates credential management across various ecosystems and tool sets. 


## How it works

1. **Authenticate.** The workflow proves its identity to Vault with GitHub's OIDC token (JWT auth, role `gh-demo`, bound to this repository and branch).
2. **Mint Chainguard tokens.** Vault issues short-lived pull tokens from the Chainguard engine:
The chainguard secrets engine uses an assumed identity and AWS IAM OIDC for authentication into Chainguard. 
   - `chainguard/creds/image-ci` for pulling the base image from `cgr.dev`
   - `chainguard/creds/python-ci` for installing packages from Chainguard Libraries
4. **Build.** Docker Buildx mounts the tokens as BuildKit secrets, so they exist only while `pip install` runs and never land in an image layer.
5. **Ship.** The push job logs in to Vault again and reads 15-minute AWS STS credentials from `aws-ecr/sts/ecr-push`, then pushes the image to ECR.

Nothing is stored as a GitHub secret. The only repository variable is `VAULT_ADDR`. TTL's for credentials can be adjusted accordingly to minimize the life of the credentials spawned while not interrupting the workflow. 

## Files

| Path | Purpose |
| --- | --- |
| `.github/workflows/vault-chainguard-build.yml` | Two-job pipeline: `build` and `push` |
| `Dockerfile` | Chainguard Python image, installs dependencies using mounted secrets |
| `app.py`, `requirements.txt` | Tiny sample app |

## Vault setup

- **JWT auth** with the GitHub OIDC issuer, and a role (`gh-demo`) bound to this repository, with a policy that allows reading the credential paths below.
- **Chainguard secrets engine** mounted at `chainguard/` with roles `image-ci` and `python-ci`.
- **AWS secrets engine** mounted at `aws-ecr/` with the role `ecr-push` (`assumed_role`), which assumes an IAM role scoped to push to a single ECR repository.

The policy for the `gh-demo` role needs `read` on:

```
chainguard/creds/image-ci
chainguard/creds/python-ci
aws-ecr/sts/ecr-push
```

## AWS setup

The assumed IAM role needs push access scoped to one repository:

- `ecr:GetAuthorizationToken` on `*`
- On the repository ARN: `ecr:BatchCheckLayerAvailability`, `ecr:BatchGetImage`, `ecr:GetDownloadUrlForLayer`, `ecr:InitiateLayerUpload`, `ecr:UploadLayerPart`, `ecr:CompleteLayerUpload`, `ecr:PutImage`

## Chaingard setup

- Assumed identity service account setup for Vault secrets engine to interact with and mint ephemeral credentials. 

## Configuration

Set the repository variable `VAULT_ADDR` to your Vault address. The workflow `env` block holds the AWS region, ECR repository name, JWT role and audience. Adjust them for your environment. The base image path includes your Chainguard organization (`cgr.dev/<org>/python`).
