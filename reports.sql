-- Analysis queries to practise and show in interviews
USE hospital_db;

-- 1. Appointments and completed revenue per specialization
SELECT d.specialization, COUNT(*) AS appointments,
       SUM(CASE WHEN a.status = 'Completed' THEN a.consultation_fee ELSE 0 END) AS revenue
FROM appointments a JOIN doctors d ON d.doctor_id = a.doctor_id
GROUP BY d.specialization ORDER BY revenue DESC;

-- 2. Cancellation rate per doctor
SELECT u.full_name, COUNT(*) AS total,
       ROUND(100 * SUM(a.status = 'Cancelled') / COUNT(*), 1) AS cancel_percent
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id
JOIN users u ON u.user_id = d.user_id
GROUP BY d.doctor_id, u.full_name ORDER BY cancel_percent DESC;

-- 3. Busiest weekday
SELECT DAYNAME(appointment_date) AS weekday, COUNT(*) AS total
FROM appointments WHERE status <> 'Cancelled'
GROUP BY weekday ORDER BY total DESC;

-- 4. Returning patients
SELECT patient_id, COUNT(*) AS visits
FROM appointments WHERE status = 'Completed'
GROUP BY patient_id HAVING COUNT(*) > 1;

-- 5. Monthly trend with a running total (window function)
SELECT month, total, SUM(total) OVER (ORDER BY month) AS running_total
FROM (SELECT DATE_FORMAT(appointment_date, '%Y-%m') AS month, COUNT(*) AS total
      FROM appointments GROUP BY month) AS m
ORDER BY month;
