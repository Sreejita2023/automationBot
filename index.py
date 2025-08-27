from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
import time
import random

class NaukriJobBot:
    def __init__(self, email, password, location, max_jobs_per_keyword=20):
        self.email = email
        self.password = password
        self.location = location
        self.max_jobs_per_keyword = max_jobs_per_keyword
        self.driver = None
        self.main_handle = None
        self.applied_count = 0
        self.skipped_count = 0
        self.total_applied = 0
        
        # Define job keywords to cycle through
        self.job_keywords = [
            "Backend development",
            "Frontend Developer", 
            "Software Developer",
            "Fullstack Developer"
        ]
        self.current_keyword_index = 0
        
    def get_current_keyword(self):
        """Get the current job keyword"""
        return self.job_keywords[self.current_keyword_index]
    
    def move_to_next_keyword(self):
        """Move to the next job keyword"""
        self.current_keyword_index += 1
        self.applied_count = 0  # Reset count for new keyword
        return self.current_keyword_index < len(self.job_keywords)
        
    def setup_driver(self):
        """Initialize Chrome driver with optimized settings"""
        options = webdriver.ChromeOptions()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("--disable-extensions")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.main_handle = self.driver.current_window_handle
        
    def wait_for_page_load(self, timeout=30):
        """Wait for page to fully load"""
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            time.sleep(random.uniform(1, 3))  # Random delay to appear more human
        except TimeoutException:
            print("Page load timeout, continuing...")
            
    def close_popups_and_overlays(self):
        """Close any popups, banners, or overlays"""
        popup_selectors = [
            "//button[contains(text(), 'Got it') or contains(text(), 'OK') or contains(text(), 'Close')]",
            "//button[@class='crossIcon chatBot chatBot-mobile']",
            "//div[contains(@class, 'crossIcon')]",
            "//button[contains(@class, 'close')]",
            "//span[contains(@class, 'close')]",
            "//*[@id='chat-widget']//button",
            "//button[contains(@aria-label, 'close') or contains(@aria-label, 'Close')]"
        ]
        
        for selector in popup_selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                for element in elements:
                    if element.is_displayed():
                        self.safe_click(element)
                        time.sleep(1)
            except Exception:
                continue

    def close_search_backdrop(self):
        """Close the search backdrop overlay to collapse the search bar"""
        try:
            print("Checking for search backdrop overlay...")
            
            # Method 1: Remove the backdrop class using JavaScript
            backdrop_elements = self.driver.find_elements(By.CSS_SELECTOR, ".nI-gNb-backdrop--show")
            if backdrop_elements:
                print("Found backdrop overlay, removing it...")
                for backdrop in backdrop_elements:
                    # Remove the --show class to hide the backdrop
                    self.driver.execute_script(
                        "arguments[0].classList.remove('nI-gNb-backdrop--show');", 
                        backdrop
                    )
                print("Backdrop overlay removed")
                time.sleep(1)
            
            # Method 2: Click outside the search area to collapse it
            try:
                # Click on the page body or any safe area outside search
                body = self.driver.find_element(By.TAG_NAME, "body")
                self.driver.execute_script("arguments[0].click();", body)
                time.sleep(1)
            except Exception:
                pass
            
            # Method 3: Press Escape key to close expanded search
            try:
                from selenium.webdriver.common.action_chains import ActionChains
                ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
                time.sleep(1)
            except Exception:
                pass
                
            # Verify backdrop is gone
            backdrop_check = self.driver.find_elements(By.CSS_SELECTOR, ".nI-gNb-backdrop--show")
            if not backdrop_check:
                print("Search backdrop successfully closed")
                return True
            else:
                print("Search backdrop still present, continuing anyway...")
                return False
                
        except Exception as e:
            print(f"Error closing search backdrop: {str(e)}")
            return False
                
    def safe_click(self, element):
        """Safely click an element using multiple methods"""
        try:
            # Scroll to element
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(0.5)
            
            # Try regular click first
            if element.is_enabled() and element.is_displayed():
                element.click()
                return True
        except ElementClickInterceptedException:
            pass
        except Exception:
            pass
            
        try:
            # Try JavaScript click
            self.driver.execute_script("arguments[0].click();", element)
            return True
        except Exception:
            pass
            
        return False

    def is_placeholder_element(self, job_element):
        """Check if the element is a placeholder that should be ignored"""
        try:
            element_classes = job_element.get_attribute('class') or ""
            # Check for the specific placeholder class
            if "nI-gNb-header__placeholder" in element_classes:
                return True
            return False
        except Exception:
            return False
        
    def login_to_naukri(self):
        """Login to Naukri.com"""
        print("Opening Naukri.com...")
        self.driver.get("https://www.naukri.com/")
        self.wait_for_page_load()
        self.close_popups_and_overlays()
        
        try:
            # Find and click login button
            print("Clicking login...")
            login_selectors = [
                "//a[@title='Naukri Login']",
                "//a[contains(@class, 'login')]",
                "//a[text()='Login']",
                "//button[text()='Login']"
            ]
            
            login_clicked = False
            for selector in login_selectors:
                try:
                    login_element = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    if self.safe_click(login_element):
                        login_clicked = True
                        break
                except TimeoutException:
                    continue
                    
            if not login_clicked:
                raise Exception("Could not find login button")
                
            self.wait_for_page_load()
            
            # Enter credentials
            print("Entering credentials...")
            
            # Email field
            email_selectors = [
                "//input[@placeholder='Enter your active Email ID / Username']",
                "//input[@type='email']",
                "//input[@name='email']",
                "//input[@id='usernameField']"
            ]
            
            email_field = None
            for selector in email_selectors:
                try:
                    email_field = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    break
                except TimeoutException:
                    continue
                    
            if not email_field:
                raise Exception("Could not find email field")
                
            email_field.clear()
            email_field.send_keys(self.email)
            time.sleep(1)
            
            # Password field
            password_selectors = [
                "//input[@type='password']",
                "//input[@placeholder='Enter your password']",
                "//input[@name='password']"
            ]
            
            password_field = None
            for selector in password_selectors:
                try:
                    password_field = self.driver.find_element(By.XPATH, selector)
                    break
                except NoSuchElementException:
                    continue
                    
            if not password_field:
                raise Exception("Could not find password field")
                
            password_field.clear()
            password_field.send_keys(self.password)
            time.sleep(1)
            
            # Click login button
            login_btn_selectors = [
                "//button[contains(@class, 'btn-primary')]",
                "//button[text()='Login']",
                "//input[@type='submit']",
                "//button[@type='submit']"
            ]
            
            login_btn_clicked = False
            for selector in login_btn_selectors:
                try:
                    login_btn = self.driver.find_element(By.XPATH, selector)
                    if self.safe_click(login_btn):
                        login_btn_clicked = True
                        break
                except NoSuchElementException:
                    continue
                    
            if not login_btn_clicked:
                raise Exception("Could not find login submit button")
                
            print("Logging in...")
            self.wait_for_page_load(45)
            
            # Check if login was successful
            if "login" not in self.driver.current_url.lower() and "naukri.com" in self.driver.current_url:
                print("Login successful!")
                return True
            else:
                # Check for error messages
                error_elements = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'Invalid') or contains(text(), 'incorrect') or contains(text(), 'error')]")
                if error_elements:
                    print(f"Login failed: {error_elements[0].text}")
                else:
                    print("Login failed: Unknown error")
                return False
                
        except Exception as e:
            print(f"Login error: {str(e)}")
            return False
            
    def navigate_to_jobs_page(self):
        """Navigate to the jobs homepage"""
        print("Navigating to jobs page...")
        try:
            self.driver.get("https://www.naukri.com/mnjuser/homepage")
            self.wait_for_page_load()
            self.close_popups_and_overlays()
            print("Reached jobs page")
            return True
        except Exception as e:
            print(f"Navigation error: {str(e)}")
            return False
            
    def search_jobs(self):
        """Search for jobs using the expanded search interface"""
        current_keyword = self.get_current_keyword()
        print(f"Searching for '{current_keyword}' jobs in '{self.location}'...")
        
        try:
            # Click on search placeholder to expand search
            search_selectors = [
                "//span[contains(@class, 'nI-gNb-sb__placeholder') and contains(text(), 'Search jobs')]",
                "//div[contains(@class, 'nI-gNb-sb__placeholder')]",
                "//input[contains(@placeholder, 'Search jobs')]"
            ]
            
            search_clicked = False
            for selector in search_selectors:
                try:
                    search_element = WebDriverWait(self.driver, 15).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    if self.safe_click(search_element):
                        search_clicked = True
                        print("Expanded search panel")
                        break
                except TimeoutException:
                    continue
                    
            if not search_clicked:
                print("Could not expand search, trying alternative method...")
                # Try direct input approach
                try:
                    keyword_input = self.driver.find_element(By.XPATH, "//input[contains(@placeholder, 'Skills') or contains(@class, 'suggestor-input')]")
                    self.safe_click(keyword_input)
                    search_clicked = True
                except:
                    pass
            
            time.sleep(2)
            
            # Wait for expanded container
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'nI-gNb-sb__main--expand') or contains(@class, 'expanded')]"))
                )
            except TimeoutException:
                print("Expanded search container not found, continuing...")
            
            # Select job type as "Job"
            try:
                # First try to click the dropdown to open it
                job_type_dropdown_selectors = [
                    "//input[@id='jobType']",
                    "//div[contains(@class, 'dropdownMainContainer')]//input[@name='jobType']",
                    "//input[contains(@class, 'ddInput') and @placeholder='Select job type']"
                ]
                
                job_type_selected = False
                for selector in job_type_dropdown_selectors:
                    try:
                        job_type_input = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        
                        # Click to open dropdown
                        self.safe_click(job_type_input)
                        time.sleep(1)
                        
                        # Wait for dropdown options to appear
                        try:
                            WebDriverWait(self.driver, 3).until(
                                EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'dropdownContainer')]"))
                            )
                        except:
                            pass
                        
                        # Look for the "Job" option specifically (not "Jobs" or "Internship")
                        job_option_selectors = [
                            "//div[contains(@class, 'dropdownContainer')]//div[text()='Job' and not(contains(text(), 's'))]",
                            "//div[contains(@class, 'dropdown')]//li[text()='Job']",
                            "//div[contains(@class, 'dropdown')]//span[text()='Job']",
                            "//div[contains(@class, 'dropdownPrimary')]//div[normalize-space(text())='Job']"
                        ]
                        
                        job_option_found = False
                        for option_selector in job_option_selectors:
                            try:
                                job_option = WebDriverWait(self.driver, 3).until(
                                    EC.element_to_be_clickable((By.XPATH, option_selector))
                                )
                                
                                if self.safe_click(job_option):
                                    print("Selected job type: Job")
                                    job_type_selected = True
                                    job_option_found = True
                                    break
                            except:
                                continue
                        
                        if job_option_found:
                            break
                            
                        # If dropdown options not found, try typing approach with more precision
                        if not job_option_found:
                            job_type_input.clear()
                            # Type "Job" and immediately press Enter to avoid partial matches
                            job_type_input.send_keys("Job")
                            time.sleep(0.5)
                            job_type_input.send_keys(Keys.ENTER)
                            
                            # Verify if "Job" was selected (not "Jobs" or "Internship")
                            time.sleep(1)
                            current_value = job_type_input.get_attribute('value')
                            if current_value and current_value.strip().lower() == 'job':
                                print("Selected job type: Job (via typing)")
                                job_type_selected = True
                                break
                            else:
                                print(f"Unexpected value selected: {current_value}")
                                # Try to clear and select again
                                job_type_input.clear()
                                continue
                        
                    except Exception as e:
                        print(f"Job type selector {selector} failed: {str(e)}")
                        continue
                
                if not job_type_selected:
                    print("Could not select job type, continuing without it")
                    
            except Exception as e:
                print(f"Could not set job type: {str(e)}")
            
            # Enter job keyword
            keyword_selectors = [
                "//div[contains(@class, 'nI-gNb-sb__keywords')]//input[contains(@class, 'suggestor-input')]",
                "//input[contains(@placeholder, 'Skills') or contains(@placeholder, 'skills')]",
                "//input[contains(@class, 'suggestor-input')]"
            ]
            
            keyword_entered = False
            for selector in keyword_selectors:
                try:
                    keyword_input = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    self.safe_click(keyword_input)
                    keyword_input.clear()
                    time.sleep(1)
                    keyword_input.send_keys(current_keyword)
                    time.sleep(2)
                    keyword_input.send_keys(Keys.ENTER)
                    print(f"Entered keyword: {current_keyword}")
                    keyword_entered = True
                    break
                except Exception as e:
                    continue
                    
            if not keyword_entered:
                print("Could not enter job keyword")
            
            time.sleep(2)
            
            # Click search button
            search_btn_selectors = [
                "//button[contains(@class, 'nI-gNb-sb__icon-wrapper')]",
                "//button[contains(@class, 'search')]",
                "//button[@type='submit']",
                "//input[@type='submit']"
            ]
            
            search_initiated = False
            for selector in search_btn_selectors:
                try:
                    search_btn = self.driver.find_element(By.XPATH, selector)
                    if self.safe_click(search_btn):
                        search_initiated = True
                        print("Initiated job search")
                        break
                except:
                    continue
                    
            
            if search_initiated:
                print("Loading search results...")
                
                # FIXED: Close the search backdrop overlay immediately after search
                time.sleep(2)  # Brief wait for search to initiate
                self.close_search_backdrop()
                
                self.wait_for_page_load(30)
                
                # Wait for job results to load
                try:
                    WebDriverWait(self.driver, 20).until(
                        EC.presence_of_element_located((By.XPATH, "//*[@data-job-id or contains(@class, 'jobTuple')]"))
                    )
                    print("Search results loaded")
                    
                    # Ensure search backdrop is closed after results load
                    self.close_search_backdrop()
                    
                    return True
                except TimeoutException:
                    print("Search results took too long to load")
                    # Try to close backdrop even if results didn't load
                    self.close_search_backdrop()
                    return False
            else:
                print("Could not initiate search")
                return False
                
        except Exception as e:
            print(f"Search error: {str(e)}")
            # Always try to close backdrop in case of error
            self.close_search_backdrop()
            return False
            
    def apply_to_jobs(self):
        """Apply to jobs from search results - UPDATED with placeholder filtering"""
        current_keyword = self.get_current_keyword()
        print(f"Starting job application process for '{current_keyword}' (max {self.max_jobs_per_keyword} jobs)...")
        
        # Make sure search backdrop is closed before processing jobs
        self.close_search_backdrop()
        time.sleep(2)
        
        applied_jobs = set()  # Track applied job IDs to avoid duplicates
        
        # Only process first page since we don't want to go to next page
        print("Processing job results...")
        
        try:
            # Find all job elements
            job_selectors = [
                "//*[@data-job-id]",
                "//div[contains(@class, 'jobTuple')]",
                "//article[contains(@class, 'job')]"
            ]
            
            jobs = []
            for selector in job_selectors:
                try:
                    jobs = self.driver.find_elements(By.XPATH, selector)
                    if jobs:
                        break
                except:
                    continue
            
            if not jobs:
                print("No jobs found on this page")
                return False
            
            print(f"Found {len(jobs)} job elements")

            # Filter out placeholder elements
            valid_jobs = []
            for job in jobs:
                if not self.is_placeholder_element(job):
                    valid_jobs.append(job)
                else:
                    print("Skipping placeholder element")
            
            print(f"Valid jobs after filtering: {len(valid_jobs)}")
            
            if not valid_jobs:
                print("No valid jobs found after filtering")
                return False
            
            for i, job in enumerate(valid_jobs):
                if self.applied_count >= self.max_jobs_per_keyword:
                    break
                    
                try:
                    # Get job ID to avoid duplicates
                    job_id = job.get_attribute('data-job-id')
                    if not job_id:
                        job_id = f"job_{i}"
                        
                    if job_id in applied_jobs:
                        continue
                        
                    applied_jobs.add(job_id)
                    
                    # Scroll to job and click
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", job)
                    time.sleep(1)
                    
                    if self.safe_click(job):
                        # Wait for new tab to open
                        WebDriverWait(self.driver, 10).until(lambda d: len(d.window_handles) > 1)
                        self.driver.switch_to.window(self.driver.window_handles[-1])
                        
                        # Check if job is applicable
                        if self.process_job_application():
                            self.applied_count += 1
                            self.total_applied += 1
                            print(f"Applied to job {self.applied_count}/{self.max_jobs_per_keyword} for '{current_keyword}'")
                        else:
                            self.skipped_count += 1
                            
                        # Close tab and return to main window
                        self.driver.close()
                        self.driver.switch_to.window(self.main_handle)
                        
                        # Make sure backdrop is closed when returning to main window
                        self.close_search_backdrop()
                        
                        # Random delay between applications
                        time.sleep(random.uniform(2, 5))
                    
                except Exception as e:
                    print(f"Error processing job {i+1}: {str(e)}")
                    # Ensure we're back on main window
                    if len(self.driver.window_handles) > 1:
                        try:
                            self.driver.close()
                        except:
                            pass
                    self.driver.switch_to.window(self.main_handle)
                    # Close backdrop when returning to main window
                    self.close_search_backdrop()
                    continue
                    
        except Exception as e:
            print(f"Error processing jobs: {str(e)}")
            return False
        
        return True
        
    def process_job_application(self):
        """Process individual job application - UPDATED to handle external applications"""
        try:
            self.wait_for_page_load(15)
            page_source = self.driver.page_source.lower()
            
            # Check if already applied
            if any(text in page_source for text in ['applied', 'application sent', 'already applied']):
                print("Already applied to this job")
                return False
            
            # UPDATED: Handle external applications
            if any(text in page_source for text in ['apply on company site', 'external site', 'company website', 'visit company website']):
                print("External application detected - clicking and handling...")
                
                # Find external apply button
                external_apply_selectors = [
                    "//button[contains(text(), 'Apply on company site')]",
                    "//a[contains(text(), 'Apply on company site')]",
                    "//button[contains(text(), 'Visit company website')]",
                    "//a[contains(text(), 'Visit company website')]",
                    "//button[contains(@class, 'external')]//span[contains(text(), 'Apply')]",
                    "//a[contains(@class, 'external-apply')]"
                ]
                
                external_clicked = False
                current_tabs = len(self.driver.window_handles)
                
                for selector in external_apply_selectors:
                    try:
                        external_btn = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        
                        if self.safe_click(external_btn):
                            print("Clicked external apply button")
                            time.sleep(3)  # Wait for new tab to open
                            
                            # Check if a new tab opened
                            if len(self.driver.window_handles) > current_tabs:
                                print("New tab opened for external application")
                                # Switch to the new tab briefly to let it load
                                new_tab = self.driver.window_handles[-1]
                                self.driver.switch_to.window(new_tab)
                                time.sleep(2)  # Brief pause to let it load
                                
                                # Close the external tab and return to original
                                self.driver.close()
                                self.driver.switch_to.window(self.driver.window_handles[-1])  # Back to job detail page
                                
                                print("Handled external application - closed external tab")
                                external_clicked = True
                                break
                            else:
                                print("External click didn't open new tab")
                                external_clicked = True
                                break
                                
                    except Exception as e:
                        print(f"External apply selector failed: {str(e)}")
                        continue
                
                if external_clicked:
                    # Count as applied since we clicked the external link
                    return True
                else:
                    print("Could not find or click external apply button")
                    return False
                
            # Find and click regular apply button for direct applications
            apply_selectors = [
                "//button[@id='apply-button']",
                "//button[contains(@class, 'apply') and not(contains(@class, 'disabled'))]",
                "//a[contains(@class, 'apply')]",
                "//button[text()='Apply' or contains(text(), 'Apply')]",
                "//button[contains(@class, 'btn-apply')]"
            ]
            
            for selector in apply_selectors:
                try:
                    apply_btn = WebDriverWait(self.driver, 8).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    if self.safe_click(apply_btn):
                        print("Applied directly via Naukri")
                        time.sleep(2)  # Wait for application to process
                        return True
                except TimeoutException:
                    continue
                    
            print("Apply button not found")
            return False
            
        except Exception as e:
            print(f"Application error: {str(e)}")
            return False
            
    def run(self):
        """Main execution method - UPDATED to cycle through keywords"""
        try:
            print("Starting Naukri Job Application Bot...")
            
            # Setup
            self.setup_driver()
            
            # Login
            if not self.login_to_naukri():
                raise Exception("Login failed")
                
            # Navigate to jobs page
            if not self.navigate_to_jobs_page():
                raise Exception("Could not reach jobs page")
                
            # Process each keyword
            while self.current_keyword_index < len(self.job_keywords):
                current_keyword = self.get_current_keyword()
                print(f"\n=== Processing keyword: {current_keyword} ===")
                
                # Search for jobs with current keyword
                if not self.search_jobs():
                    print(f"Job search failed for '{current_keyword}', moving to next keyword")
                    if not self.move_to_next_keyword():
                        break
                    continue
                    
                # Apply to jobs for current keyword
                if self.apply_to_jobs():
                    print(f"Completed {self.applied_count} applications for '{current_keyword}'")
                else:
                    print(f"Failed to apply to jobs for '{current_keyword}'")
                
                # Move to next keyword
                if not self.move_to_next_keyword():
                    break
                    
                # Brief pause before next keyword
                print("Moving to next keyword...")
                time.sleep(5)
            
        except Exception as e:
            print(f"Critical error: {str(e)}")
        finally:
            if self.driver:
                print("Closing browser...")
                self.driver.quit()
                
        print(f"\n=== FINAL RESULTS ===")
        print(f"Total applications sent: {self.total_applied}")
        print(f"Total jobs skipped: {self.skipped_count}")
        return self.total_applied, self.skipped_count

# Usage example
if __name__ == "__main__":
    # Configuration - MOVE TO ENVIRONMENT VARIABLES OR CONFIG FILE
    EMAIL = "sreejitasen12@gmail.com"  # Replace with your email
    PASSWORD = "Bankura@123"       # Replace with your password
    LOCATION = "Noida"
    MAX_JOBS_PER_KEYWORD = 20  # Maximum number of jobs to apply per keyword
    
    # Create and run bot
    bot = NaukriJobBot(
        email=EMAIL,
        password=PASSWORD, 
        location=LOCATION,
        max_jobs_per_keyword=MAX_JOBS_PER_KEYWORD
    )
    
    applied, skipped = bot.run()
    print(f"\nFinal Summary:")
    print(f"Total applications sent: {applied}")
    print(f"Total jobs skipped: {skipped}")