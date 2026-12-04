# 6F AI Agent Demo

Browser → public Application Load Balancer → two EC2 web servers.
GitHub Actions → Systems Manager → a third EC2 that runs the AI diagnosis on demand using Amazon Bedrock Nova Lite.
All AWS instances run in N. Virginia (us-east-1).

## Set up once

1. Create an empty GitHub repo with default branch main. Use a public demo repo if your plan only offers environment reviewers on public repos.
2. AWS: Use an existing VPC and two public subnets in different Availability Zones in us-east-1. Both must route to an internet gateway.
   Use an existing GitHub OIDC role trusted for repo:OWNER/REPO:ref:refs/heads/main.
   The role needs CloudFormation stack management, EC2/ELB provisioning, IAM role and instance profile management with PassRole, SSM parameter read and Run Command, and target health read.
   In GitHub **Settings → Secrets and variables → Actions → Variables**, add AWS_ROLE_ARN, VPC_ID, SUBNET_A, and SUBNET_B.
   Confirm your AWS account permits Amazon Bedrock Nova Lite (amazon.nova-lite-v1:0) in us-east-1.
3. In **Settings → Environments**, create repair-approval. Add a required reviewer and add an environment secret APPROVED_REPAIR with value enabled.
   Use a lab main branch that accepts direct pushes from the workflow token. For a solo demo, leave Prevent self-review off.
4. Push these files to main. Under **Actions**, run **1 - Create AWS** on main. It creates the stack and starts **2 - Deploy**.
   Open the successful deployment's summary and click **Open the demo** to see Version - 1.
   If the initial push also started a deployment before the stack existed, use the deployment launched by the create workflow.

## Deploy Version - 2

In app/site.py, change VERSION to "Version - 2", open a PR and merge it to main.
**2 - Deploy** updates both servers and checks the live page. Open its summary to see the URL and deployed version.
You can also change TITLE or put any quoted text in VERSION.

## Test the AI repair

Merge these changes one at a time and let each repair finish before trying the next.

| Test | Change in app/site.py | Expected fix |
| --- | --- | --- |
| Python syntax | Replace the VERSION line with **VERSION = "Version - 2** (omit the closing quote) | Add the closing quote |
| Environment mismatch | Change the ENVIRONMENT line to **ENVIRONMENT = "qa"** | Restore **ENVIRONMENT = "demo"** |

1. **2 - Deploy** fails validation and highlights the error before touching either server.
2. **3 - AI Repair** shows the proposed diff and the Bedrock explanation in its run summary.
3. Click **Review deployments → repair-approval → Approve and deploy**.
   The workflow commits the approved patch to main and immediately dispatches **2 - Deploy**.
4. **Verify deployment success** waits for the new deployment to finish and links to its result.

The AI explains the failure. The repair script generates the patch for the two supported errors.
A newer commit on main invalidates older approvals. A failed recovery deployment ends with a failed status.

## Clean up

Run **4 - Delete AWS** on main and enter delete. This removes the CloudFormation stack.
The existing VPC, subnets and GitHub OIDC role remain. The three EC2 instances, public IPv4 addresses, ALB and Bedrock usage can incur charges.
