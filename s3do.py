import os
from typing import Optional

import boto3
import fire
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE_PATH = ".s3do.env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE_PATH, env_file_encoding='utf-8')

    ENDPOINT_URL: str
    AWS_ACCESS_KEY_ID: str
    AWS_SECRET_ACCESS_KEY: str
    REGION_NAME: str
    BUCKET: Optional[str] = ""


class OvhS3Do:
    def __init__(self):
        settings = Settings()
        self.s3 = boto3.client(
                's3',
                endpoint_url=settings.ENDPOINT_URL,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.REGION_NAME,
        )
        self.bucket = settings.BUCKET

    def list_buckets(self):
        response = self.s3.list_buckets()
        print("Available Buckets:")
        for bucket in response['Buckets']:
            print(f"- {bucket['Name']}")

    def set_bucket(self, bucket):
        with open(ENV_FILE_PATH, "r") as file:
            lines = file.readlines()
        new_lines = []
        for line in lines:
            if line.strip().startswith("BUCKET="):
                new_lines.append(f"BUCKET='{bucket}'\n")
            else:
                new_lines.append(line)
        with open(ENV_FILE_PATH, "w") as file:
            file.writelines(new_lines)
        print(f"Bucket name set to '{bucket}'")

    def __bucket(self, bucket=None):
        if bucket:
            return bucket
        if self.bucket:
            return self.bucket
        raise Exception("No bucket provided and bucket not set. Use set_bucket command.")


    def upload_file(self, file_path, bucket=None):
        bucket = self.__bucket(bucket)
        file_name = os.path.basename(file_path)
        self.s3.upload_file(file_path, bucket, file_name)
        print(f"Uploaded {file_name} to bucket {self.bucket}")

    def list_files(self, bucket=None, page_size=5):
        bucket = self.__bucket(bucket)
        paginator = self.s3.get_paginator('list_objects_v2')
        page_iterator = paginator.paginate(Bucket=bucket, PaginationConfig={'PageSize': page_size})
        for page in page_iterator:
            if 'Contents' in page:
                for obj in page['Contents']:
                    print(f"{obj['Key']} ({obj['Size']} bytes)")
                input("Press Enter to continue to next page...")
            else:
                print("No files found.")
                break

    def download_file(self, file_name, bucket=None, destination_path=None):
        bucket = self.__bucket(bucket)
        if not destination_path:
            destination_path = "./" + file_name
        self.s3.download_file(bucket, file_name, destination_path)
        print(f"Downloaded {file_name} to {destination_path}")

    def delete_file(self, file_name, bucket=None):
        bucket = self.__bucket(bucket)
        self.s3.delete_object(Bucket=bucket, Key=file_name)
        print(f"Deleted {file_name}")


if __name__ == '__main__':
    fire.Fire(OvhS3Do)
