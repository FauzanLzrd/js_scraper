import scrapy
import json
import logging
import uuid
from jobstreet_scraper.graphql_query import JOB_DETAILS_QUERY


class JobstreetApiSpider(scrapy.Spider):
    name = 'jobstreet_api'

    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'ITEM_PIPELINES': {},
        'DOWNLOADER_MIDDLEWARES': {},
        'ROBOTSTXT_OBEY': False,
    }

    def __init__(self, keywords='data analyst', page=1, page_size=32, country='indonesia', max_jobs=None, *args, **kwargs):
        super(JobstreetApiSpider, self).__init__(*args, **kwargs)
        self.keywords = keywords
        self.page = int(page)
        self.page_size = int(page_size)
        self.country = country.lower()
        self.sourcesystem = 'houston'
        self.max_jobs = int(max_jobs) if max_jobs else None
        self.jobs_collected = 0
        
        # Country configurations
        self.country_config = {
            'indonesia': {
                'url_prefix': 'id',
                'site_key': 'ID-Main'
            },
            'malaysia': {
                'url_prefix': 'my',
                'site_key': 'MY-Main'
            },
            'singapore': {
                'url_prefix': 'sg',
                'site_key': 'SG-Main'
            }
        }
        
        if self.country not in self.country_config:
            raise ValueError(f"Invalid country: {country}. Must be one of: {', '.join(self.country_config.keys())}")
        
        self.url_prefix = self.country_config[self.country]['url_prefix']
        self.site_key = self.country_config[self.country]['site_key']

    def start_requests(self):
        url = (
            f'https://{self.url_prefix}.jobstreet.com/api/jobsearch/v5/search'
            f'?siteKey={self.site_key}'
            f'&sourcesystem={self.sourcesystem}'
            f'&page={self.page}'
            f'&keywords={self.keywords}'
            f'&pageSize={self.page_size}'
        )
        
        headers = {
            'accept': 'application/json, text/plain, */*',
        }
        
        logging.info(f'Fetching URL: {url}')
        yield scrapy.Request(url=url, headers=headers, callback=self.parse)
    
    def build_job_detail_request(self, job_id):
        """Build GraphQL request payload for job details."""
        session_id = str(uuid.uuid4())
        correlation_id = str(uuid.uuid4())
        visitor_id = str(uuid.uuid4())
        
        # Country code mapping
        country_code_map = {
            'indonesia': 'ID',
            'malaysia': 'MY',
            'singapore': 'SG'
        }
        
        payload = {
            'operationName': 'jobDetails',
            'variables': {
                'jobId': job_id,
                'jobDetailsViewedCorrelationId': correlation_id,
                'sessionId': session_id,
                'zone': 'asia-4',
                'locale': f'en-{country_code_map[self.country]}',
                'languageCode': 'en',
                'countryCode': country_code_map[self.country],
                'timezone': 'Asia/Makassar',
                'visitorId': visitor_id,
                'isAuthenticated': False
            },
            'query': JOB_DETAILS_QUERY
        }
        
        headers = {
            'accept': '*/*',
            'content-type': 'application/json',
            'origin': f'https://{self.url_prefix}.jobstreet.com',
            'referer': f'https://{self.url_prefix}.jobstreet.com/job/{job_id}',
            'seek-request-brand': 'jobstreet',
            'seek-request-country': country_code_map[self.country],
            'x-seek-ec-sessionid': session_id,
            'x-seek-ec-visitorid': session_id,
            'x-seek-site': 'chalice'
        }
        
        return payload, headers

    def parse(self, response):
        try:
            data = json.loads(response.text)
            
            # Yield the search results
            yield {
                'type': 'search_results',
                'response_data': data,
                'url': response.url,
                'status': response.status,
                'page': self.page,
            }
            
            # Yield requests for each job's details
            jobs_on_page = 0
            if 'data' in data:
                for job in data['data']:
                    # Check if we've reached max_jobs
                    if self.max_jobs and self.jobs_collected >= self.max_jobs:
                        logging.info(f'Reached max_jobs limit: {self.max_jobs}')
                        return
                    
                    job_id = job.get('id')
                    if job_id:
                        payload, headers = self.build_job_detail_request(job_id)
                        yield scrapy.Request(
                            url=f'https://{self.url_prefix}.jobstreet.com/graphql',
                            method='POST',
                            body=json.dumps(payload),
                            headers=headers,
                            callback=self.parse_job_details,
                            meta={'job_id': job_id, 'listing_data': job},
                            dont_filter=True
                        )
                        self.jobs_collected += 1
                        jobs_on_page += 1
            
            # Check if we need to fetch more pages
            if 'solMetadata' in data:
                total_jobs = data['solMetadata'].get('totalJobCount', 0)
                jobs_fetched = (self.page - 1) * self.page_size + jobs_on_page
                
                # Continue to next page if:
                # 1. We haven't reached max_jobs (if set)
                # 2. There are more jobs available
                should_continue = True
                if self.max_jobs:
                    should_continue = self.jobs_collected < self.max_jobs
                else:
                    should_continue = jobs_fetched < total_jobs
                
                if should_continue:
                    self.page += 1
                    next_url = (
                        f'https://{self.url_prefix}.jobstreet.com/api/jobsearch/v5/search'
                        f'?siteKey={self.site_key}'
                        f'&sourcesystem={self.sourcesystem}'
                        f'&page={self.page}'
                        f'&keywords={self.keywords}'
                        f'&pageSize={self.page_size}'
                    )
                    logging.info(f'Fetching next page: {self.page} (jobs collected: {self.jobs_collected})')
                    yield scrapy.Request(
                        url=next_url,
                        headers={'accept': 'application/json, text/plain, */*'},
                        callback=self.parse
                    )
            
        except json.JSONDecodeError as e:
            logging.error(f'Failed to parse JSON response: {e}')
            yield {
                'error': 'Failed to parse JSON response',
                'response_text': response.text,
                'url': response.url,
            }
    
    def parse_job_details(self, response):
        try:
            data = json.loads(response.text)
            
            yield {
                'type': 'job_details',
                'job_id': response.meta['job_id'],
                'listing_data': response.meta['listing_data'],
                'job_details': data,
                'url': response.url,
                'status': response.status,
            }
            
        except json.JSONDecodeError as e:
            logging.error(f'Failed to parse job details JSON response: {e}')
            yield {
                'type': 'job_details_error',
                'job_id': response.meta.get('job_id'),
                'error': 'Failed to parse JSON response',
                'response_text': response.text,
                'url': response.url,
            }