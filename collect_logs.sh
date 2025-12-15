#!/bin/bash

# Central machine's directory to store all logs
LOG_DESTINATION="/path/to/central_log_storage/"
mkdir -p $LOG_DESTINATION

# A file containing the IP addresses of all your VMs, one per line
VM_IPS_FILE="vm_ips.txt"

while IFS= read -r vm_ip
do
  echo "Collecting logs from $vm_ip..."
  # Use scp to copy the entire remote_log directory
  # Assumes you have SSH key-based auth set up for passwordless login
  scp -r user@$vm_ip:/path/to/p4-final-victoria-rafael-project4/remote_log/ $LOG_DESTINATION/logs_from_$vm_ip/
done < "$VM_IPS_FILE"

echo "Log collection complete."