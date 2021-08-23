# RC Database Backup Script

Python script to back up the MySQL database, zip it and upload to a specified s3 bucket. 
This is tested and confirmed to work with Python 3.6 and above.

### Pre-requisites:
* Operating System: Linux
* Python version: 3.x
* zip linux utility needs to be installed

### Install dependent libraries
The script uses the following external libraries to achieve the objective. 

* **pymysql:** To make connection to the MySQl DB Server.
* **boto3:** To upload backup files to the AWS S3 bucket.

They can be installed using the following command:

> pip3 install -r requirements.txt

**Note:** The command needs to be run from within the project directory.

### Command line arguments:
While starting the script, following arguments need to be passed in the command line.

* **--username***   :   Username for the MySQL server. 
* **--password***   :   Password for the MySQL user.
* **--interval**    :   The interval tag that needs to the added to the backup file. Default value for interval is 
                        "Daily".
* **--environment** :   The name of the environment in which to take the backup from. 
                        Allowed values are _development_, _rc_uat_ and _as_prod_. Default value: development.
* **--config_file_path**:   The path where to look for the configuration files. 
                            By default, it points to _./config/configuration.json_.
                            Useful while scheduling the script via cronjobs.
* **--max_days**        :   Number of days to keep the backup in the server. Default value: 0. 

**Required arguments*

### Starting the script:
    python3 backup_db.py --username=admin --password=admin_password --tags={"Key_1":"Value_1", "Key_2":"Value_2"} 
    