#!usr/bin/env python3


import argparse
import datetime
import json
import os
import shutil
import subprocess
import time

import boto3
import pymysql

import fluentd_logger

LOGGER_TAG = 'rc.database.backup'


def parse_command_line_arguments():
    """ Parses the arguments passed in the command line for use in the script.

    There are no arguments passed to the function, since they are directly fetched from the arguments provided while
    starting the script in command line.

    Returns the parsed argument as a Namespace.
    """
    action = parse_command_line_arguments.__name__
    try:
        # Parse the command line arguments
        parser = argparse.ArgumentParser()
        parser.add_argument('-u', '--username', required=True, type=str, help="Username of the MySQL server.")
        parser.add_argument('-p', '--password', required=True, type=str, help="Password for the MySQL username.")
        parser.add_argument('-i', '--interval', default="Daily", type=str,
                            help="The value for the interval tag that needs to be added to the backup file in the \
                            S3 bucket.")
        parser.add_argument('-e', '--environment', default="development", type=str,
                            help="The name of the environment to take the backup from.")
        parser.add_argument('-c', '--config_file_path', default='./config/configuration.json', type=str, help="Path to\
                            the configuration file. Default path is ./config/configuration.json. While running\
                            the script using cronjob make sure to mention the absolute path to the configuration file")
        parser.add_argument('-m', '--max_days', default=0, type=int, help="The number of days the backup can to be kept\
                            in the server")
        return parser.parse_args()
    except argparse.ArgumentError as error:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error', error='{} cannot be null!'.format(error))
    except argparse.ArgumentTypeError as error:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error', error=error)


def fetch_environment_variables(config_file_name, environment):
    action = fetch_all_db_names.__name__
    try:
        with open(config_file_name) as config_file:
            configuration = json.loads(config_file.read())
            return configuration[environment]
    except NameError as error:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='Unknown configuration {}. '
                                            'Should be either of development, rc_uat or as_prod'.format(error))


def create_new_directory(name):
    try:
        if os.stat(name):
            print('Directory "' + name + '" already exists')
    except FileNotFoundError:
        os.mkdir(name)
        print('Directory "' + name + '" created successfully')


def fetch_all_db_names():
    action = fetch_all_db_names.__name__
    connection = pymysql.connect(host=config["host"], port=int(config["port"]), user=args.username,
                                 password=args.password, db='rc_item_retail_db')
    try:
        all_db_names_query = "SHOW DATABASES LIKE 'rc_%_db'"
        with connection.cursor() as cursor:
            cursor.execute(all_db_names_query)
            result = cursor.fetchall()
            connection.commit()
        all_db_names = [i[0] for i in result]
        return all_db_names
    except Exception as error:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='Exception occurred while fetching databases: {}'.format(error))
    finally:
        connection.close()


def backup_dbs(backup_path):
    action = backup_dbs.__name__
    try:
        start_time = datetime.datetime.now()
        print("Starting database backup at {}...".format(start_time.strftime('%m-%d-%Y %H:%M:%S')))

        all_dbs = fetch_all_db_names()

        # Backup all DBs
        for db_name in all_dbs:
            dump_cmd = 'mysqldump -u' + args.username + ' -p' + args.password + ' --routines ' + db_name + ' > ' \
                       + backup_path + '/rc-as-' + db_name + '-' + str(time.strftime('%d-%m-%Y')) + '.sql'

            # Start database backup
            print(db_name + ' backup in progress...')
            exec_cmd = subprocess.Popen([dump_cmd], shell=True)
            exec_cmd.communicate()

            # Check the status of the backup command
            if exec_cmd.returncode == 0:
                print('Backup complete: ' + db_name)
            else:
                fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                              error='Error occurred during backup of {0}. Command: {1}'
                                              .format(db_name, exec_cmd))
            print('--------------------------------------------------------')
    except Exception as exception:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error', error='Exception occurred:{}'.format(exception))
    finally:
        end_time = datetime.datetime.now()
        print("DB Backup process ended at {}".format(end_time.strftime('%m-%d-%Y %H:%M:%S')))
        print("Time taken: {}".format(end_time - start_time))
        print('--------------------------------------------------------')


def compress_backup(file_name, base_path):
    action = compress_backup.__name__
    try:
        print('Compressing the database backup...')
        print(base_path)
        print(shutil.make_archive(base_name=base_path + '/' + file_name, format='zip', root_dir=str(base_path + '/'),
                                  base_dir=file_name))
    except FileNotFoundError:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='File {0}/{1} not found'.format(base_path, file_name))


class ObjectTaggingException(BaseException):
    pass


def upload_backup_to_s3(file_path, bucket, s3_folder_name):
    """
    Upload the file to the s3 bucket and add relevant tags to the object.

    :param file_path        :   Absolute path of the file to be uploaded to S3
    :param bucket           :   S3 bucket name
    :param s3_folder_name   :   Name of the folder within the S3 bucket where the file needs to be uploaded.
                                Even though S3 does not support folder structures, this will help in having
                                a logical hierarchy.
    """
    action = upload_backup_to_s3.__name__
    s3_client = boto3.client('s3')
    key = s3_folder_name + '/' + 'rc-as-' + str(time.strftime('%d-%m-%Y')) + '.zip'
    try:
        error = s3_client.upload_file(file_path, bucket, key)
        print('Backup file successfully uploaded to S3 bucket: {}.'.format(bucket))
        print('--------------------------------------------------------')
        result = s3_client.put_object_tagging(Bucket=bucket, Key=key,
                                              Tagging={
                                                  'TagSet': [
                                                      {
                                                          'Key': 'interval',
                                                          'Value': args.interval
                                                      },
                                                      {
                                                          'Key': 'type',
                                                          'Value': config['type']
                                                      },
                                                      {
                                                          'Key': 'customer',
                                                          'Value': config['customer']
                                                      }
                                                  ]
                                              }
                                              )
        if result:
            print("Tags added to S3 key {}.".format(key))
        else:
            raise ObjectTaggingException
        return error
    except ObjectTaggingException:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='Error while adding tags to the key {}.'.format(key))
    except BaseException as error:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='Error occurred while uploading file to S3 bucket {}.'.format(error))


def remove_backup_file(backup_path: str, max_days):
    """ Removes the directory identified by the backup_path variable.

    :param backup_path: The absolute path to the directory that needs to be removed/deleted.
    """
    action = remove_backup_file.__name__
    try:
        if max_days == 0:
            if shutil.rmtree(backup_path) is None:
                print('Backup file deleted from server successfully.')
        elif max_days == 1:
            for item in os.listdir(backup_path):
                target_object = backup_path + '/' + item

                # Extract the last modified time from the file's metadata and determine the age
                last_modified = os.stat(target_object).st_mtime

                age_of_object_since_epoch = datetime.timedelta(seconds=last_modified).days
                total_days_since_epoch = datetime.timedelta(seconds=time.time()).days

                age = total_days_since_epoch - age_of_object_since_epoch

                # Based on the age and object type (file or directory), execute the appropriate remove command.
                if age > max_days:
                    if os.path.isfile(target_object):
                        os.remove(target_object)
                        print('File "' + item + '" deleted from the server successfully!')
                    elif os.path.isdir(target_object):
                        shutil.rmtree(target_object)
                        print('Directory "' + item + '" deleted from the server successfully!')

                # Delete the parent directory if it is empty
                if not os.listdir(backup_path):
                    os.remove(backup_path)
        else:
            raise ValueError('max_days should be 0 or 1')
    except FileNotFoundError as unknown_object:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='Error while deleting file. '
                                            'Given object does not exists - {}'.format(unknown_object))
    except PermissionError as object_name:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='Permission denied to access/remove the object - {}'.format(object_name))
    except BaseException as error:
        fluentd_logger.log_to_fluentd(action, LOGGER_TAG, 'error',
                                      error='An error occurred while removing old backups - {}'.format(error))


# Setting backup path and folder name for each day
args = parse_command_line_arguments()
config = fetch_environment_variables(args.config_file_path, args.environment)

backup_dir_path = str(config['backup_path']) + str(config['backup_directory_name'])
monthly_path = backup_dir_path + '/' + time.strftime('%B-%Y').lower()
daily_path = monthly_path + '/' + 'rc-as-' + str(time.strftime('%d-%m-%Y'))
s3_folder = time.strftime('%Y') + '/' + time.strftime('%m')

create_new_directory(backup_dir_path)

create_new_directory(monthly_path)

create_new_directory(daily_path)

backup_dbs(daily_path)

compress_backup('rc-as-' + str(time.strftime('%d-%m-%Y')), monthly_path)

upload_error = upload_backup_to_s3(daily_path + '.zip', config["s3_bucket"], s3_folder)

if upload_error is None:
    remove_backup_file(monthly_path, args.max_days)
    fluentd_logger.log_to_fluentd(LOGGER_TAG, 'database_backup', status='success',
                                  message='Database backed up successfully', error=None)
