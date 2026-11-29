Feature: OSU updates

Scenario: Download of manifest in Silent updates
Given TV is powered off, and is in BGM, and is connected to network
When Check for updates is called from BGM
Then OSU should download manifest

Scenario: Not connected to network in Silent updates
Given TV is powered off, and is in BGM, and is not connected to network
When Check for updates is called from BGM
Then OSU should not download the manifest


Scenario: DLMs updates are available in Silent updates
Given TV is powered off, and is in BGM, and is connected to network
When the current manifest is different from the downloaded manifest 
Then OSU should download encrypted DLMs and verify the hash and size of the DLMs

Scenario: Download of manifest in Check for updates from Menu
Given TV is powered on, and is connected to network
When Check for updates is selected from Menu
Then OSU should download manifest

Scenario: DLMs updates are available from Check for updates from Menu
Given TV is powered on, and is connected to network
When Check for updates is selected from Menu
Then OSU should download DLMs and verify the hash and size of the DLMs

Scenario: check for updates every 24 hours
Given TV is powered off, and is connected to network
When TV is not turned on for last 24 hrs, And TV goes to silent updates
Then OSU should do  check for updates for DLMs


Scenario: Updates in Idle state on 7th day after downloads
Given TV is powered on, and is connected to network, 
When TV is in Idle state, and DLMs are already downloaded
Then OSU should notify user about updates, and then install the DLMs and reboot


Feature: OSU Updater

Scenario: OSU updates available
Given TV is powered on, and is connected to network 
When OSU updates are available
Then OSU should be updated


Feature: Rollback 

Scenario: Saving snapshot of current binaries( DLMs, bundles and config)
Given TV is powered on, and is connected to network  
When Updating manifest and DLMs
Then Save the current manifest, and DLMs as a backup

Scenario: Using the saved snapshots to recover
Given TV is powered on, and is connected to network  
When DLMs updates failed
Then revert to the backed up manifest and DLMs 

Scenario: DLMs updates are available, but failed from Check for updates from Menu
Given TV is powered on, and is connected to network
When Check for updates is selected from Menu And One of the DLM failed to update
Then OSU should revert to the backed up manifest and DLMs and show the UI notification

Scenario: DLMs updates are successful from Check for updates from Menu
Given TV is powered on, and is connected to network
When Check for updates is selected from Menu And all DLMs, and binaries successfully updated And everything works fine
Then OSU should delete the backed up files


Feature: Secure downloads


Scenario: Secure download of manifest and apps
Given TV is powered off, and is in BGM, and is connected to network
When Check for updates is called from BGM
Then OSU should download manifest and DLMs securely using https protocol

Scenario: Download of encrypted manifest and apps
Given TV is powered off, and is in BGM, and is connected to network
When Check for updates is called from BGM And current manifest is different from the newly downloaded manifest
Then OSU should download encrypted manifest and DLMs


Feature: User notifications

Scenario: DLMs updates are successful from Check for updates from Menu
Given TV is powered on, and is connected to network
When Check for updates is selected from Menu, and current 
Then OSU should trigger UI notifications about successful update

Scenario: DLMs updates failed from Check for updates from Menu
Given TV is powered on, and is connected to network
When Check for updates is selected from Menu, and current 
Then OSU should trigger UI notifications with error message for failures

Scenario: TV reboot after updates
Given TV is powered on 
When TV Reboots after Updates, and TV is in reboot loop and rollback fails to recover 
Then OSU(??) trigger UI to initiate factory reset



Feature: Resource Optimization

Scenario: Memory and CPU footprint
Given TV is powered on, and is connected to network
When Check for updates is selected from menu
Then OSU's CPU and RAM usage should not go beyond the thresholds  (??) while updating

Scenario: Disk space check before Update
Given TV is powered on, and is connected to network
When Check for updates is selected from menu
Then OSU should do partition disk space checks

Feature: Minimal Downtime
TO DO


Feature: Unified manifest

Scenario: Download Unified manifest
Given
When
Then



Feature: Metrics

Scenario: Report current running hash
Given TV is powered on, and is connected to network
When OSU updated manifest and DLMs in the last session
Then OSU should report the current running manifest's hash 

