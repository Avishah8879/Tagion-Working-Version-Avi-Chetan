from apscheduler.schedulers.background import BackgroundScheduler
import logging

# logging.basicConfig(level=logging.DEBUG)
# logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()
scheduler.start()
# logger.info("Scheduler đã khởi động thành công.")
