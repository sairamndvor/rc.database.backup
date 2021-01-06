# RC Database Backup Script

Python script to backup the MySQL database, zip it and upload to a specified s3 bucket. 
This is tested and confirmed to work with Python 3.6 and above.

### Pre-requisites:
* Operating System: Linux
* zip linux utility needs to be installed


### Command line arguments:
While starting the script, following arguments need to be passed in the command line.

* **--username***   :   Username for the MySQL server. 
* **--password***   :   Password for the MySQL user.
* **--interval**    :   The interval tag that needs to the added to the backup file. Default value for interval is 
                        "Daily".

**Required arguments*

### Starting the script:
    python3 backup_db.py --username=admin --password=admin_password --tags={"Key_1":"Value_1", "Key_2":"Value_2"} 
    