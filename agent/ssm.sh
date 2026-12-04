#!/usr/bin/env bash
set -euo pipefail
instance=$1
command=$2
execution_timeout=${3:-180}
for attempt in {1..30}; do
  status=$(aws ssm describe-instance-information \
    --filters "Key=InstanceIds,Values=$instance" \
    --query 'InstanceInformationList[0].PingStatus' --output text)
  [[ $status == Online ]] && break
  sleep 5
done
[[ $status == Online ]] || { echo "SSM offline on $instance" >&2; exit 1; }
id=$(aws ssm send-command --instance-ids "$instance" --document-name AWS-RunShellScript \
  --parameters "$(jq -cn --arg command "$command" --arg limit "$execution_timeout" '{commands:[$command],executionTimeout:[$limit]}')" \
  --query Command.CommandId --output text)
deadline=$((SECONDS + execution_timeout + 60))
while (( SECONDS < deadline )); do
  if result=$(aws ssm get-command-invocation --instance-id "$instance" --command-id "$id" 2>/dev/null); then
    case $(jq -r .Status <<< "$result") in
      Success) jq -r .StandardOutputContent <<< "$result"; exit 0 ;;
      Pending|InProgress|Delayed) ;;
      *) jq -r '.StatusDetails, .StandardErrorContent' <<< "$result" >&2; exit 1 ;;
    esac
  fi
  sleep 5
done
echo "SSM command timed out on $instance" >&2
exit 1
