# React migration feature inventory

Baseline recorded before introducing React. Existing Django templates, URLs and migrations remain operational. The React frontend uses HttpOnly rotating JWT cookies for clinic principals, Django sessions for administrative access and protected legacy downloads, and CSRF for same-origin mutations. Existing bearer JWT clients remain supported. Backend services will be reused and missing write APIs validated explicitly.

## Phases

1. Record the baseline and identify access/API gaps.
2. Extend Django APIs and test permission boundaries.
3. Build Vite React with role-aware navigation, reusable data views and forms.
4. Wire each workflow to the API or retain its legacy entry point pending verification.
5. Run API, React build, component and browser checks, then update matrix and deployment guidance.

## Template parity matrix

| Existing template | Existing functionality | React route | Required backend API | Implementation | Verification |
|---|---|---|---|---|---|
| `aboutus.html` | About Us | `/about` | Static clinic information | Implemented | Build verified; functional scenario pending |
| `add_medical_record.html` | Create record and attachments | `/doctor/medical-records/:patient/new` | POST web/medical-record/:patient (multipart) | Implemented | API scenario; UI action pending |
| `advanced_search.html` | Doctor, appointment and record search | `/search` | GET search, search-history | Implemented | Build verified; functional scenario pending |
| `ai_base.html` | AI layout | `(layout)` | React shell/provider | Implemented | Browser scenario |
| `ai_booking.html` | Conversational booking and confirmation | `/ai/appointments` | GET/POST AI booking, confirm | Implemented | Build verified; functional scenario pending |
| `ai_chat.html` | RAG chatbot and citations | `/ai/chat` | GET/POST AI chat | Implemented | Browser scenario |
| `ai_insights.html` | Analytics, sentiment and prediction | `/ai/insights` | GET/POST AI insight operations | Implemented | Build verified; functional scenario pending |
| `ai_summary.html` | Doctor-reviewed summary | `/ai/summary/:patient` | GET/POST authorized summaries, review | Implemented | Build verified; functional scenario pending |
| `analytics_dashboard.html` | Admin revenue and activity analytics | `/administrator/dashboard` | GET dashboard, analytics | Implemented | Browser scenario |
| `appointmentlist.html` | Upcoming appointments and cancellation | `/patient/appointments` | GET/POST/PATCH/DELETE appointments | Implemented | Browser scenario |
| `appointmentpage.html` | Find dentist by name/location | `/patient/find-dentist` | GET doctors, availability | Implemented | Browser scenario |
| `bookappointment.html` | Normal slot booking | `/patient/book/:doctor` | GET web/availability/:doctor, POST web/book | Implemented | Browser scenario |
| `bookemergencyappointment.html` | Same-day booking and surcharge | `/patient/emergency/book/:doctor` | GET web/availability/:doctor, POST web/book (emergency) | Implemented | Build verified; functional scenario pending |
| `clinic_head.html` | Shared styles and scripts | `(layout)` | Theme, metadata and CSS | Implemented | Browser scenario |
| `clinic_navigation.html` | Shared role-based navigation | `(layout)` | Role-aware navigation | Implemented | Browser scenario |
| `contactus.html` | Contact form | `/contact` | POST public/contact | Implemented | API scenario; UI action pending |
| `create_recurring_appointment.html` | Recurring appointment intent | `/patient/recurring/:doctor` | GET recurring-appointments, POST web/recurring | Implemented | API scenario; UI action pending |
| `create_treatment_plan.html` | Treatment creation with sessions | `/doctor/treatment-plans/:patient/new` | POST web/treatment-plan/:patient | Implemented | API scenario; UI action pending |
| `doctor_dashboard.html` | Doctor schedule, revenue and ratings | `/doctor/dashboard` | GET dashboard (doctor) | Implemented | Browser scenario |
| `doctor_profile.html` | Clinic profile and approved reviews | `/doctors/:doctor` | GET doctors/:id, public reviews | Implemented | API scenario; UI action pending |
| `doctorpage.html` | Doctor enquiry and login | `/for-doctors` | POST public/doctor-enquiry, web/login | Implemented | API scenario; UI action pending |
| `doctorschedule.html` | Daily doctor schedule and actions | `/doctor/schedule` | GET appointments; POST web/appointment-actions | Implemented | Browser scenario |
| `emergencyappointmentpage.html` | Emergency dentist search | `/patient/emergency` | GET doctors, availability | Implemented | Build verified; functional scenario pending |
| `enable_2fa.html` | Enable/disable two-factor auth | `/security` | GET/POST web/security/two-factor | Implemented | Build verified; functional scenario pending |
| `export_data.html` | CSV exports | `/administrator/exports` | GET exports/appointments, payments, medical-records | Implemented | Build verified; functional scenario pending |
| `generate_report.html` | Generate PDF/CSV | `/administrator/reports/new` | POST reports | Implemented | Browser scenario |
| `index.html` | Homepage | `/` | GET public/doctors (approved reviews), public clinic details | Implemented | Browser scenario |
| `join_waitlist.html` | Waitlist entry | `/patient/waitlist/:doctor` | GET waitlist, POST web/waitlist | Implemented | API scenario; UI action pending |
| `login.html` | Patient/doctor/admin sign-in | `/login` | POST web/login, verify, refresh, logout; GET web/session | Implemented | Browser scenario |
| `mark_no_show.html` | Mark missed visit | `/doctor/no-show/:id` | POST web/appointment-actions (no-show) | Implemented | Build verified; functional scenario pending |
| `medical_records.html` | Record history, allergies and images | `/patient/medical-records` | GET medical-records, allergies, private-media | Implemented | API scenario; UI action pending |
| `notifications.html` | Notifications and mark-as-read | `/notifications` | GET notifications; PATCH notifications/:id | Implemented | Build verified; functional scenario pending |
| `offline.html` | Safe offline shell | `/offline` | Public-only PWA shell | Implemented | Build verified; functional scenario pending |
| `otp.html` | Password reset and OTP verification | `/forgot-password` | POST web/reset/request, reset/confirm | Implemented | API scenario; UI action pending |
| `patient_dashboard.html` | Patient metrics and recent records | `/patient/dashboard` | GET dashboard (patient) | Implemented | Browser scenario |
| `payment.html` | Checkout or pending cash | `/patient/payment/:appointment` | POST web/checkout/:appointment | Implemented | Build verified; functional scenario pending |
| `payment_history.html` | Payment list and verified invoice | `/payments` | GET payments; GET invoice | Implemented | Build verified; functional scenario pending |
| `payment_success.html` | Payment status and invoice | `/patient/payment-status/:payment` | GET payments/:id | Implemented | Build verified; functional scenario pending |
| `prescription.html` | Consultation completion and prescription | `/doctor/prescription/:id` | POST web/appointment-actions (complete) | Implemented | Browser scenario |
| `rate_doctor.html` | Verified review creation | `/patient/review/:doctor` | POST web/reviews/:doctor; GET ratings | Implemented | API scenario; UI action pending |
| `registrationpage.html` | Patient registration | `/register` | POST auth/register, web/login | Implemented | Build verified; functional scenario pending |
| `reschedule_appointment.html` | Change appointment slot | `/patient/appointments/:id/reschedule` | PATCH appointments/:id | Implemented | Build verified; functional scenario pending |
| `treatment_plan_details.html` | Treatment sessions and progress | `/treatment-plans/:id` | GET treatment-plans/:id; PATCH web/treatment-session/:id | Implemented | Build verified; functional scenario pending |
| `userdetail.html` | Patient personal details | `/patient/profile` | GET/PATCH web/profile | Implemented | Build verified; functional scenario pending |
| `userhistory.html` | Past appointments and prescriptions | `/patient/history` | GET appointment-history | Implemented | Browser scenario |
| `userhomepage.html` | Patient home and navigation | `/patient` | GET dashboard, appointments, notifications | Implemented | Browser scenario |
| `verify_2fa.html` | Verify login challenge | `/verify-2fa` | POST web/verify | Implemented | Build verified; functional scenario pending |
| `view_reports.html` | Report list and private downloads | `/administrator/reports` | GET reports, report download, schedules | Implemented | Browser scenario |
| `view_treatment_plans.html` | Treatment plan list | `/treatment-plans` | GET treatment-plans | Implemented | Build verified; functional scenario pending |

## Existing URL routes and API endpoints

All paths below are retained. DRF router resources retain their existing list/detail methods; missing methods require role-specific validation.

| Scope | Route/resource | View or class | Name |
|---|---|---|---|
| HTML | `` | `views.homepage` | home |
| HTML | `contactus/` | `views.contactus` | contact |
| HTML | `about/` | `views.about` | about |
| HTML | `fordoctor/` | `views.fordoctor` | fordoctor |
| HTML | `login/` | `views.login` | login |
| HTML | `register/` | `views.register` | register |
| HTML | `otp/` | `views.otp` | otp |
| HTML | `userhp/<uemailid>/` | `views.userhomepage` | userhp |
| HTML | `appoitment/<uemailid>/` | `views.appointment` | appointment |
| HTML | `emergencyappoitment/<uemailid>/` | `views.emergencyappointment` | emergencyappointment |
| HTML | `applist/<uemailid>/` | `views.appointmentlist` | applist |
| HTML | `history/<uemailid>/` | `views.history` | history |
| HTML | `userdetail/<uemailid>/` | `views.userdetail` | userdetail |
| HTML | `doctorschedule/<demail>/` | `views.doctorschedule` | doctors |
| HTML | `prescriptionpage/<uemail>/` | `views.prescription` | prescription |
| HTML | `userlogout/` | `views.userlogout` | userlogout |
| HTML | `bookappoitment/<demailid>` | `views.bookuserappointment` | bookappointment |
| HTML | `bookemergencyappoitment/<demailid>` | `views.bookemergencyappointment` | bookemergencyappointment |
| HTML | `rate-doctor/<doctor_email>/` | `views.rate_doctor` | rate_doctor |
| HTML | `doctor-profile/<doctor_email>/` | `views.doctor_profile` | doctor_profile |
| HTML | `stripe/webhook/` | `views.stripe_webhook` | stripe_webhook |
| HTML | `payment/<int:appointment_id>/` | `views.process_payment` | process_payment |
| HTML | `payment-success/<int:payment_id>/` | `views.payment_success` | payment_success |
| HTML | `download-invoice/<int:payment_id>/` | `views.download_invoice` | download_invoice |
| HTML | `payment-history/<user_email>/` | `views.payment_history` | payment_history |
| HTML | `medical-records/<user_email>/` | `views.medical_records` | medical_records |
| HTML | `add-medical-record/<patient_email>/` | `views.add_medical_record` | add_medical_record |
| HTML | `notifications/` | `views.notifications` | notifications |
| HTML | `mark-notification-read/<int:notification_id>/` | `views.mark_notification_read` | mark_notification_read |
| HTML | `patient-dashboard/<user_email>/` | `views.patient_dashboard` | patient_dashboard |
| HTML | `doctor-dashboard/<doctor_email>/` | `views.doctor_dashboard` | doctor_dashboard |
| HTML | `create-recurring-appointment/<doctor_email>/` | `views.create_recurring_appointment` | create_recurring_appointment |
| HTML | `reschedule-appointment/<int:appointment_id>/` | `views.reschedule_appointment` | reschedule_appointment |
| HTML | `join-waitlist/<doctor_email>/` | `views.join_waitlist` | join_waitlist |
| HTML | `create-treatment-plan/<patient_email>/` | `views.create_treatment_plan` | create_treatment_plan |
| HTML | `view-treatment-plans/<user_email>/` | `views.view_treatment_plans` | view_treatment_plans |
| HTML | `treatment-plan-details/<int:plan_id>/` | `views.treatment_plan_details` | treatment_plan_details |
| HTML | `mark-no-show/<int:appointment_id>/` | `views.mark_no_show` | mark_no_show |
| HTML | `enable-2fa/` | `views.enable_2fa_view` | enable_2fa_view |
| HTML | `disable-2fa/` | `views.disable_2fa_view` | disable_2fa_view |
| HTML | `request-2fa-otp/` | `views.request_2fa_otp` | request_2fa_otp |
| HTML | `verify-2fa/` | `views.verify_2fa_view` | verify_2fa_view |
| HTML | `advanced-search/` | `views.advanced_search` | advanced_search |
| HTML | `generate-report/` | `views.generate_report_view` | generate_report |
| HTML | `view-reports/` | `views.view_reports` | view_reports |
| HTML | `analytics-dashboard/` | `views.analytics_dashboard` | analytics_dashboard |
| HTML | `export-data/` | `views.export_data_view` | export_data |
| HTML | `export-appointments-csv/` | `views.export_appointments_csv` | export_appointments_csv |
| HTML | `export-payments-csv/` | `views.export_payments_csv` | export_payments_csv |
| HTML | `export-medical-records-csv/` | `views.export_medical_records_csv` | export_medical_records_csv |
| HTML | `api/revenue-analytics/` | `views.api_revenue_analytics` | api_revenue_analytics |
| HTML | `api/appointment-trends/` | `views.api_appointment_trends` | api_appointment_trends |
| HTML | `api/doctor-performance/` | `views.api_doctor_performance` | api_doctor_performance |
| HTML | `offline/` | `views.offline_page` | offline_page |
| /api/v1/ | `users` | `api_views.UserViewSet` | api-users |
| /api/v1/ | `doctors` | `api_views.DoctorViewSet` | api-doctors |
| /api/v1/ | `appointments` | `api_views.AppointmentViewSet` | api-appointments |
| /api/v1/ | `appointment-history` | `api_views.AppointmentHistoryViewSet` | api-appointment-history |
| /api/v1/ | `recurring-appointments` | `api_views.RecurringAppointmentViewSet` | api-recurring-appointments |
| /api/v1/ | `waitlist` | `api_views.WaitlistViewSet` | api-waitlist |
| /api/v1/ | `medical-records` | `api_views.MedicalRecordViewSet` | api-medical-records |
| /api/v1/ | `allergies` | `api_views.PatientAllergyViewSet` | api-allergies |
| /api/v1/ | `payments` | `api_views.PaymentViewSet` | api-payments |
| /api/v1/ | `ratings` | `api_views.DoctorRatingViewSet` | api-ratings |
| /api/v1/ | `notifications` | `api_views.NotificationViewSet` | api-notifications |
| /api/v1/ | `treatment-plans` | `api_views.TreatmentPlanViewSet` | api-treatment-plans |
| /api/v1/ | `treatment-sessions` | `api_views.TreatmentSessionViewSet` | api-treatment-sessions |
| /api/v1/ | `auth/register/` | `api_views.api_register` | api-register |
| /api/v1/ | `auth/login/` | `api_views.api_login` | api-login |
| /api/v1/ | `auth/request-2fa/` | `api_views.api_request_2fa` | api-request-2fa |
| /api/v1/ | `auth/verify-2fa/` | `api_views.api_verify_2fa` | api-verify-2fa |
| /api/v1/ | `auth/refresh/` | `api_views.ClinicRefreshView.as_view()` | api-refresh |
| /api/v1/ | `auth/revoke/` | `api_views.TokenBlacklistView.as_view()` | api-revoke |
| /api/v1/ | `search/` | `api_views.api_search` | api-search |
| /api/v1/ | `statistics/` | `api_views.api_statistics` | api-statistics |
| /api/v1/ | `` | `include(router.urls)` | — |
| /ai/ | `chat/` | `views.chat` | chat |
| /ai/ | `appointments/` | `views.appointments` | appointments |
| /ai/ | `confirm/<int:proposal_id>/` | `views.confirm_appointment` | confirm |
| /ai/ | `insights/` | `views.insights` | insights |
| /ai/ | `summary/<str:patient_email>/` | `views.summary` | summary |
| Project | `health/` | `health` | health |
| Project | `private-report/<int:report_id>/` | `private_report` | private_report |
| Project | `admin/` | `admin.site.urls` | — |
| Project | `private-media/<path:name>` | `private_media` | private_media |
| Project | `api/v1/schema/` | `user_passes_test(is_admin)(SpectacularAPIView.as_view())` | schema |
| Project | `api/v1/docs/` | `user_passes_test(is_admin)(SpectacularSwaggerView.as_view(url_name='schema'))` | swagger |
| Project | `api/v1/` | `include('home.api_urls')` | — |
| Project | `ai/` | `include('clinic_ai.urls')` | — |
| Project | `` | `include('home.urls')` | — |

## Models, admin and service inventory

No schema or admin registration will be deleted. Existing admin import/export configurations remain.

### `home/models.py`

- `UserDetail` — name, email, contact, dateofbirth, gender, address, pincode, password, save
- `UserContacts` — name, email, contact, message, date
- `DoctorsMessage` — name, email, contact, message, date
- `DoctorDetail` — name, email, contact, experience, clinicname, city, consultationfee, password, save
- `bookappointment` — username, useremail, doctorname, doctoremail, clinicname, city, appdate, apptime, consultationfee, payment, reminder_sent_at
- `appointmenthistory` — username, useremail, doctorname, doctoremail, appdate, apptime, consultationfee, payment, prescription
- `DoctorRating` — doctor, patient, rating, review, created_at, updated_at, is_verified, __str__
- `MedicalRecord` — patient, doctor, appointment, diagnosis, treatment_provided, medications, notes, teeth_treated, procedure_type, follow_up_required, follow_up_date, created_at, updated_at, __str__
- `MedicalImage` — medical_record, image, image_type, description, uploaded_at, __str__
- `PatientAllergy` — patient, allergy_name, severity, notes, added_date, __str__
- `Payment` — appointment, patient, doctor, amount, payment_method, payment_status, transaction_id, payment_date, verified_at, stripe_checkout_session_id, stripe_payment_intent_id, stripe_charge_id, stripe_customer_id, invoice_number, invoice_generated, notes, __str__, save
- `AppointmentFeedback` — appointment, patient, doctor, overall_rating, doctor_rating, clinic_rating, comments, would_recommend, created_at, __str__
- `Notification` — user, doctor, title, message, notification_type, is_read, created_at, __str__
- `RecurringAppointment` — FREQUENCY_CHOICES, patient, doctor, frequency, start_date, end_date, time, is_active, created_at, __str__
- `AppointmentReschedule` — appointment, old_date, old_time, new_date, new_time, reason, rescheduled_by, rescheduled_at, __str__
- `AppointmentWaitlist` — patient, doctor, preferred_date, preferred_time, notes, is_active, notified, created_at, __str__
- `AppointmentNoShow` — appointment, patient, doctor, appointment_date, appointment_time, marked_at, notes, __str__
- `TreatmentPlan` — patient, doctor, title, description, total_sessions, completed_sessions, start_date, estimated_end_date, total_cost, paid_amount, is_active, created_at, __str__
- `TreatmentSession` — treatment_plan, session_number, scheduled_date, scheduled_time, STATUS_CHOICES, status, notes, completed_at, __str__
- `TwoFactorAuth` — user, doctor, otp_code, attempts, created_at, expires_at, is_used, is_enabled, __str__, is_valid
- `UserRole` — ROLE_CHOICES, user, doctor, role, is_active, assigned_at, assigned_by, __str__
- `Permission` — name, codename, description, RESOURCE_CHOICES, resource, ACTION_CHOICES, action, created_at, __str__
- `RolePermission` — role, permission, granted_at, granted_by, __str__
- `AuditLog` — user, doctor, ACTION_CHOICES, action, resource_type, resource_id, description, ip_address, user_agent, timestamp, request_method, request_path, status_code, __str__
- `APIRateLimit` — user, doctor, ip_address, endpoint, request_count, window_start, last_request, is_blocked, blocked_until, __str__
- `SearchHistory` — user, doctor, search_query, search_type, filters, results_count, searched_at, __str__
- `Report` — REPORT_TYPE_CHOICES, STATUS_CHOICES, report_type, title, description, generated_by_user, generated_by_doctor, file_path, file_format, status, error_message, start_date, end_date, generated_at, completed_at, __str__
- `ReportSchedule` — FREQUENCY_CHOICES, report_type, frequency, recipients, is_active, last_run, next_run, created_at, __str__
- `AnalyticsCache` — cache_key, cache_data, expires_at, created_at, __str__, is_valid
- `RateLimitBucket` — key, count, expires_at

### `clinic_ai/models.py`

- `KnowledgeDocument` — title, file, approved, indexed, indexed_at, uploaded_at, __str__
- `KnowledgeChunk` — document, sequence, text
- `ChatMessage` — patient, role, content, citations, created_at
- `AppointmentProposal` — patient, action, arguments, description, created_at, confirmed_at
- `ReviewedSummary` — patient, doctor, content, created_at, reviewed_at

### `home/admin.py`

- `UserDetailAdmin` — list_display, search_fields, list_filter
- `UserContactAdmin` — list_display, search_fields, list_filter
- `DoctorsContactAdmin` — list_display, search_fields, list_filter
- `DoctorDetailAdmin` — list_display, search_fields, list_filter
- `AppointmentAdmin` — list_display, search_fields, list_filter
- `AppointmentHistoryAdmin` — list_display, search_fields, list_filter
- `DoctorRatingAdmin` — list_display, search_fields, list_filter, readonly_fields
- `MedicalRecordAdmin` — list_display, search_fields, list_filter, readonly_fields, date_hierarchy
- `MedicalImageAdmin` — list_display, search_fields, list_filter, readonly_fields
- `PatientAllergyAdmin` — list_display, search_fields, list_filter, readonly_fields
- `PaymentAdmin` — actions, list_display, search_fields, list_filter, readonly_fields, date_hierarchy, has_add_permission, confirm_cash_payments
- `AppointmentFeedbackAdmin` — list_display, search_fields, list_filter, readonly_fields
- `NotificationAdmin` — list_display, search_fields, list_filter, readonly_fields, get_recipient
- `RecurringAppointmentAdmin` — list_display, search_fields, list_filter, readonly_fields
- `AppointmentRescheduleAdmin` — list_display, search_fields, list_filter, readonly_fields
- `AppointmentWaitlistAdmin` — list_display, search_fields, list_filter, readonly_fields
- `AppointmentNoShowAdmin` — list_display, search_fields, list_filter, readonly_fields
- `TreatmentPlanAdmin` — list_display, search_fields, list_filter, readonly_fields, get_progress
- `TreatmentSessionAdmin` — list_display, search_fields, list_filter, readonly_fields
- `TwoFactorAuthAdmin` — list_display, search_fields, list_filter, readonly_fields, get_recipient
- `UserRoleAdmin` — list_display, search_fields, list_filter, readonly_fields, get_user
- `PermissionAdmin` — list_display, search_fields, list_filter, readonly_fields
- `RolePermissionAdmin` — list_display, search_fields, list_filter, readonly_fields
- `AuditLogAdmin` — list_display, search_fields, list_filter, readonly_fields, date_hierarchy, get_actor, has_add_permission, has_change_permission
- `APIRateLimitAdmin` — list_display, search_fields, list_filter, readonly_fields
- `SearchHistoryAdmin` — list_display, search_fields, list_filter, readonly_fields, date_hierarchy, get_user
- `ReportAdmin` — list_display, search_fields, list_filter, readonly_fields, date_hierarchy
- `ReportScheduleAdmin` — list_display, search_fields, list_filter, readonly_fields
- `AnalyticsCacheAdmin` — list_display, search_fields, list_filter, readonly_fields, has_add_permission

### `clinic_ai/admin.py`

- `KnowledgeDocumentForm` — clean_file
- `KnowledgeDocumentAdmin` — form, list_display, readonly_fields, actions, save_model, index_documents
- `ReviewedSummaryAdmin` — list_display, readonly_fields

### `home/serializers.py`

- `UserDetailSerializer` — class configuration
- `DoctorDetailSerializer` — average_rating, total_ratings, get_average_rating, get_total_ratings
- `BookAppointmentSerializer` — class configuration
- `AppointmentHistorySerializer` — class configuration
- `RecurringAppointmentSerializer` — patient_name, doctor_name
- `AppointmentRescheduleSerializer` — class configuration
- `AppointmentWaitlistSerializer` — patient_name, doctor_name
- `AppointmentNoShowSerializer` — patient_name, doctor_name
- `MedicalImageSerializer` — class configuration
- `MedicalRecordSerializer` — images, patient_name, doctor_name
- `PatientAllergySerializer` — patient_name
- `PaymentSerializer` — patient_name, doctor_name
- `DoctorRatingSerializer` — patient_name, doctor_name
- `AppointmentFeedbackSerializer` — patient_name, doctor_name
- `NotificationSerializer` — class configuration
- `TreatmentSessionSerializer` — class configuration
- `TreatmentPlanSerializer` — sessions, patient_name, doctor_name, progress_percentage, get_progress_percentage
- `UserRoleSerializer` — class configuration
- `AuditLogSerializer` — actor, get_actor
- `LoginSerializer` — email, password, user_type
- `RegisterSerializer` — name, email, contact, dateofbirth, gender, address, pincode, password, confirm_password, validate
- `TwoFactorVerifySerializer` — email, otp_code, user_type

### `home/views.py`

- `homepage` (line 40)
- `contactus` (line 51)
- `about` (line 84)
- `establish_session` (line 97)
- `clinic_login` (line 107)
- `fordoctor` (line 132)
- `login` (line 178)
- `register` (line 198)
- `otp` (line 269)
- `userhomepage` (line 319)
- `appointment` (line 331)
- `bookuserappointment` (line 384)
- `book_visit` (line 388)
- `emergencyappointment` (line 410)
- `bookemergencyappointment` (line 457)
- `appointmentlist` (line 462)
- `doctorschedule` (line 513)
- `prescription` (line 570)
- `userlogout` (line 621)
- `history` (line 628)
- `userdetail` (line 647)
- `rate_doctor` (line 686)
- `doctor_profile` (line 757)
- `process_payment` (line 815)
- `stripe_webhook` (line 839)
- `payment_success` (line 857)
- `download_invoice` (line 880)
- `payment_history` (line 908)
- `medical_records` (line 932)
- `add_medical_record` (line 958)
- `notifications` (line 1045)
- `mark_notification_read` (line 1071)
- `patient_dashboard` (line 1086)
- `doctor_dashboard` (line 1143)
- `create_recurring_appointment` (line 1221)
- `reschedule_appointment` (line 1277)
- `join_waitlist` (line 1319)
- `create_treatment_plan` (line 1375)
- `view_treatment_plans` (line 1445)
- `treatment_plan_details` (line 1469)
- `mark_no_show` (line 1498)
- `enable_2fa_view` (line 1557)
- `disable_2fa_view` (line 1592)
- `request_2fa_otp` (line 1619)
- `verify_2fa_view` (line 1625)
- `advanced_search` (line 1645)
- `generate_report_view` (line 1733)
- `view_reports` (line 1782)
- `analytics_dashboard` (line 1800)
- `export_appointments_csv` (line 1887)
- `export_payments_csv` (line 1914)
- `export_medical_records_csv` (line 1942)
- `export_data_view` (line 1969)
- `api_revenue_analytics` (line 1984)
- `api_appointment_trends` (line 2012)
- `api_doctor_performance` (line 2035)
- `offline_page` (line 2077)

### `clinic_ai/views.py`

- `patient_principal` (line 21)
- `limit` (line 28)
- `question_from` (line 33)
- `chat` (line 46)
- `appointments` (line 63)
- `confirm_appointment` (line 77)
- `insights` (line 88)
- `summary` (line 108)

### `home/tasks.py`

- `send_appointment_reminders` (line 27)
- `send_appointment_reminder_24hrs` (line 46)
- `cleanup_old_sessions` (line 71)
- `generate_daily_reports` (line 86)
- `send_welcome_email` (line 125)
- `send_birthday_wishes` (line 165)

### `clinic_ai/tasks.py`

- `ingest_knowledge` (line 6)

### `home/reports.py`

- `generate_daily_appointments_report` (line 28)
- `generate_monthly_revenue_report` (line 48)
- `generate_patient_statistics_report` (line 79)
- `generate_doctor_performance_report` (line 108)
- `generate_pdf_report` (line 148)
- `generate_csv_report` (line 222)
- `generate_report` (line 264)

### `home/security.py`

- `generate_otp` (line 24)
- `create_2fa_otp` (line 29)
- `verify_2fa_otp` (line 74)
- `enable_2fa` (line 89)
- `disable_2fa` (line 97)
- `is_2fa_enabled` (line 105)
- `log_audit` (line 124)
- `assign_role` (line 186)
- `remove_role` (line 206)
- `has_role` (line 226)
- `get_user_roles` (line 246)
- `has_permission` (line 263)
- `require_role` (line 298)
- `require_permission` (line 328)
- `require_2fa` (line 358)

### `home/utils.py`

- `generate_invoice_pdf` (line 21)
- `send_invoice_email` (line 171)
- `calculate_doctor_average_rating` (line 218)
- `create_notification` (line 231)
- `get_unread_notifications_count` (line 252)
- `mark_notification_as_read` (line 265)

### `home/appointments.py`

- `AppointmentError` — class configuration
- `validate_slot` (line 17)
- `slot_available` (line 30)
- `audit` (line 34)
- `book` (line 40)
- `reschedule` (line 66)
- `cancel` (line 88)

### `home/payments.py`

- `PaymentError` — class configuration
- `consultation_amount` (line 15)
- `checkout_enabled` (line 25)
- `pending_payment` (line 31)
- `start_payment` (line 50)
- `create_checkout` (line 62)
- `apply_checkout_event` (line 90)
- `apply_refund` (line 115)

### `clinic_ai/booking.py`

- `tool` (line 12)
- `upcoming` (line 34)
- `find_dentists` (line 39)
- `propose` (line 71)
- `execute_request` (line 91)
- `confirm` (line 110)

### `clinic_ai/analytics.py`

- `operations` (line 10)
- `sentiment` (line 21)
- `run` (line 38)
- `natural_language` (line 76)
- `medical_summary` (line 83)

### `clinic_ai/knowledge.py`

- `document_text` (line 11)
- `chunk_text` (line 27)
- `ingest` (line 34)
- `retrieve` (line 61)
- `answer` (line 75)

### `clinic_ai/prediction.py`

- `features` (line 7)
- `train_and_predict` (line 14)

### `clinic_ai/providers.py`

- `AIUnavailable` — class configuration
- `request_json` (line 11)
- `gemini` (line 29)
- `embedding` (line 36)
- `generate` (line 51)
- `qdrant` (line 73)

### `home/rate_limits.py`

- `permit` (line 12)
- `DatabaseThrottle` — allow_request, wait
- `AuthenticationThrottle` — allow_request, wait

### `home/authentication.py`

- `ClinicPrincipal` — is_authenticated, is_staff, is_superuser, __init__
- `session_principal` (line 29)
- `password_signature` (line 38)
- `issue_tokens` (line 42)
- `token_principal` (line 58)
- `ClinicJWTAuthentication` — get_user
- `ClinicSessionAuthentication` — authenticate

### `home/permissions.py`

- `is_admin` (line 8)
- `doctor_has_patient` (line 12)
- `scope` (line 17)

### `home/email_service.py`

- `deliver` (line 11)
- `notify` (line 21)

### `dentalmanagement/celery.py`


## Template form and navigation details

- `aboutus.html` — fields none; URL names about, appointment, contact, fordoctor, home, login, register, userhp.
- `add_medical_record.html` — fields diagnosis, follow_up, follow_up_date, image_type, medical_images, medications, notes, procedure_type, teeth_treated, treatment; URL names doctors.
- `advanced_search.html` — fields q, type; URL names patient_dashboard.
- `ai_base.html` — fields none; URL names none.
- `ai_booking.html` — fields confirm, consent, question; URL names bookappointment, clinic_ai:appointments, clinic_ai:confirm, reschedule_appointment.
- `ai_chat.html` — fields consent, question; URL names none.
- `ai_insights.html` — fields consent, operation, question; URL names none.
- `ai_summary.html` — fields action, confirm, content, summary_id, synthetic; URL names none.
- `analytics_dashboard.html` — fields none; URL names export_data, generate_report, userhp, view_reports.
- `appointmentlist.html` — fields date, doctorname, time; URL names about, applist, appointment, contact, emergencyappointment, history, process_payment, reschedule_appointment, userdetail, userhp, userlogout.
- `appointmentpage.html` — fields dlocation, dname, doctoremail, form_type; URL names about, applist, appointment, contact, doctor_profile, history, userdetail, userhp, userlogout.
- `bookappointment.html` — fields ad, select_payment, select_time; URL names bookappointment.
- `bookemergencyappointment.html` — fields select_payment, select_time; URL names bookemergencyappointment.
- `clinic_head.html` — fields none; URL names none.
- `clinic_navigation.html` — fields none; URL names admin:index, analytics_dashboard, applist, appointment, clinic_ai:appointments, clinic_ai:chat, clinic_ai:insights, doctor_dashboard, doctors, enable_2fa_view, export_data, generate_report, medical_records, notifications, patient_dashboard, payment_history, userdetail, userlogout, view_reports, view_treatment_plans.
- `contactus.html` — fields usercontact, useremail, usermessage, username; URL names about, appointment, contact, fordoctor, home, login, register, userhp.
- `create_recurring_appointment.html` — fields end_date, frequency, start_date, time; URL names patient_dashboard.
- `create_treatment_plan.html` — fields estimated_end_date, start_date, title, total_cost, total_sessions; URL names doctor_dashboard.
- `doctor_dashboard.html` — fields none; URL names clinic_ai:summary, doctor_profile, doctors, notifications.
- `doctor_profile.html` — fields none; URL names bookappointment, rate_doctor.
- `doctorpage.html` — fields docemail, docpassword, doctorcontact, doctoremail, doctormessage, doctorname, form_type; URL names about, contact, fordoctor, home, login, register.
- `doctorschedule.html` — fields date, doctorname, form_type, time, useremail; URL names about, add_medical_record, analytics_dashboard, clinic_ai:summary, contact, create_treatment_plan, doctor_dashboard, doctor_profile, doctors, home, login, mark_no_show, notifications, userlogout.
- `emergencyappointmentpage.html` — fields dlocation, dname, doctoremail, form_type; URL names about, applist, appointment, contact, emergencyappointment, history, userdetail, userhp, userlogout.
- `enable_2fa.html` — fields none; URL names disable_2fa_view, doctor_dashboard, patient_dashboard.
- `export_data.html` — fields none; URL names analytics_dashboard, export_appointments_csv, export_medical_records_csv, export_payments_csv.
- `generate_report.html` — fields end_date, file_format, report_type, start_date; URL names analytics_dashboard.
- `index.html` — fields none; URL names about, contact, fordoctor, home, login, register.
- `join_waitlist.html` — fields notes, preferred_date, preferred_time; URL names patient_dashboard.
- `login.html` — fields cyah, email, password; URL names login, otp, register.
- `mark_no_show.html` — fields notes; URL names doctors.
- `medical_records.html` — fields none; URL names userhp.
- `notifications.html` — fields none; URL names doctors, userhp.
- `offline.html` — fields none; URL names none.
- `otp.html` — fields cnewpassword, emailid, enterotp, form_type, newpassword; URL names otp.
- `patient_dashboard.html` — fields none; URL names applist, appointment, history, medical_records, payment_history.
- `payment.html` — fields payment_method; URL names applist.
- `payment_history.html` — fields none; URL names appointment, download_invoice, userhp.
- `payment_success.html` — fields none; URL names download_invoice, process_payment, userhp.
- `prescription.html` — fields pres; URL names about, contact, doctors, home, prescription, userlogout.
- `rate_doctor.html` — fields rating, review; URL names doctor_profile.
- `registrationpage.html` — fields confirmpassword, newpassword, uaddress, ucontact, udob, uemail, ugender, uname, upincode; URL names login, register.
- `reschedule_appointment.html` — fields new_date, new_time, reason; URL names applist.
- `treatment_plan_details.html` — fields none; URL names view_treatment_plans.
- `userdetail.html` — fields none; URL names about, applist, appointment, contact, history, userdetail, userhp, userlogout.
- `userhistory.html` — fields none; URL names about, applist, appointment, contact, doctor_profile, history, rate_doctor, userdetail, userhp, userlogout.
- `userhomepage.html` — fields none; URL names about, advanced_search, applist, appointment, contact, emergencyappointment, enable_2fa_view, history, medical_records, notifications, patient_dashboard, payment_history, userdetail, userhp, userlogout, view_treatment_plans.
- `verify_2fa.html` — fields otp_code; URL names request_2fa_otp.
- `view_reports.html` — fields none; URL names analytics_dashboard, generate_report, private_report.
- `view_treatment_plans.html` — fields none; URL names patient_dashboard, treatment_plan_details.

## Identified gaps

- Most resource endpoints are scoped read-only; recurring appointments, waitlist, reviews, treatment creation and session progress need explicit write validation.
- HTML-based password reset, two-factor configuration, contact, appointment completion and private media downloads need React-compatible endpoints; administrator dashboard uses Django session rather than clinic JWT.
- Public doctor/review listing must expose approved public fields only. Financial status may be changed only by verified Stripe webhook or authorized cash confirmation.
- Audit details, report scheduling and import/export must preserve Django admin access. Search history model exists but legacy search does not consistently write it.
- Legacy recurring appointments record recurrence intent; they do not materialize future slots automatically. Keep this behavior documented while verifying creation.
- Offline support caches public static assets only. No patient response or JWT should enter frontend persistent storage.
- Live provider integration and full concurrency verification require isolated test infrastructure.


## Supplemental feature parity

| Existing endpoint or workflow | Function | React route or retained interface | Backend entry point | Implementation | Verification |
|---|---|---|---|---|---|
| Private report and medical files | Permission-checked downloads | Reports, medical records | /private-report/:id/, /private-media/:path | Reused | Report link browser-tested; file authorization scenario pending |
| Invoice generation and download | Verified payment only | /payments, /patient/payment-status/:payment | Legacy invoice download and checkout | Reused | Payment provider live test pending |
| CSV appointments, payments, records | Admin exports | /administrator/exports | /export-appointments-csv/, /export-payments-csv/, /export-medical-records-csv/ | Reused | Build verified; export UI action pending |
| Report schedules | Persist requested schedule, worker generates reports | /administrator/report-schedules | GET/POST web/report-schedules/, Celery task | Implemented | Running beat/worker pending |
| Patient allergies | View and add allergy | /patient/medical-records, /doctor/medical-records | GET/POST allergies/ | Implemented | Build verified; functional scenario pending |
| Treatment session updates | Doctor updates session progress | /doctor/treatment-session/:id | PATCH web/treatment-session/:id | Implemented | Plan creation API tested; session change pending |
| Roles, permissions, users, import/export | Staff administration | /admin/ | Django admin | Preserved | Interactive admin coverage pending |
| AI knowledge document approval/indexing | Staff knowledge management | /admin/clinic_ai/ | Django admin and AI indexing task | Preserved | Live provider and worker pending |
| Audit logging | Administrator audit history | /administrator/audit | GET web/audit/ | Implemented | Admin access API tested |
| Recurring and waitlist review | Review stored preferences | /patient/recurring, /patient/waitlists | GET recurring-appointments/, waitlist/ | Implemented | Creation, reopened-slot notification and scoped API tested; future recurring materialization remains unsupported |
| Doctor profile editing | Own profile update | /doctor/profile | GET/PATCH web/profile/ | Implemented | Build verified; functional scenario pending |
| Celery scheduled jobs | Reminders, cleanup, reports and knowledge indexing | Background process | dentalmanagement/celery.py, home/tasks.py, clinic_ai/tasks.py | Preserved/extended | Running worker/beat pending |

## REST routes and methods

Each registered resource retains GET list and detail, HEAD and OPTIONS, with role-scoped querysets. The following additional operations exist on registered routes.

- appointments: POST list, PATCH detail (reschedule), DELETE detail (cancel).
- medical-records and allergies: POST list.
- notifications: PATCH detail (mark read).
- All remaining registered resources retain read-only list/detail. React-specific writes use the explicitly validated web API shown below.

## React API additions

### /api/v1/web/

- `/api/v1/web/session/` — `api.session`
- `/api/v1/web/refresh/` — `api.refresh`
- `/api/v1/web/login/` — `api.login`
- `/api/v1/web/verify/` — `api.verify`
- `/api/v1/web/logout/` — `api.logout`
- `/api/v1/web/reset/request/` — `api.reset_request`
- `/api/v1/web/reset/confirm/` — `api.reset_confirm`
- `/api/v1/web/public/contact/` — `api.enquiry`
- `/api/v1/web/public/doctor-enquiry/` — `api.enquiry`
- `/api/v1/web/public/doctors/` — `api.public_doctors`
- `/api/v1/web/public/doctors/<str:doctor_email>/` — `api.public_doctors`
- `/api/v1/web/profile/` — `api.profile`
- `/api/v1/web/security/two-factor/` — `api.two_factor`
- `/api/v1/web/availability/<str:doctor_email>/` — `api.availability`
- `/api/v1/web/book/` — `api.book`
- `/api/v1/web/appointment-actions/<int:appointment_id>/` — `api.appointment_action`
- `/api/v1/web/recurring/` — `api.recurring`
- `/api/v1/web/waitlist/` — `api.waitlist`
- `/api/v1/web/reviews/<str:doctor_email>/` — `api.review`
- `/api/v1/web/medical-record/<str:patient_email>/` — `api.medical_record`
- `/api/v1/web/treatment-plan/<str:patient_email>/` — `api.treatment_plan`
- `/api/v1/web/treatment-session/<int:session_id>/` — `api.treatment_session`
- `/api/v1/web/checkout/<int:appointment_id>/` — `api.checkout`
- `/api/v1/web/dashboard/` — `api.dashboard`
- `/api/v1/web/search-history/` — `api.search_history`
- `/api/v1/web/reports/` — `api.reports`
- `/api/v1/web/report-schedules/` — `api.schedules`
- `/api/v1/web/audit/` — `api.admin_audit`

### /api/v1/ai/

- `/api/v1/ai/chat/` — `api.chat`
- `/api/v1/ai/appointments/` — `api.appointments`
- `/api/v1/ai/confirm/<int:proposal_id>/` — `api.confirm`
- `/api/v1/ai/insights/` — `api.insights`
- `/api/v1/ai/summary/<str:patient_email>/` — `api.summary`

## Current admin configuration inventory

### home/admin.py

- **UserDetailAdmin** (admin.ModelAdmin) — admin.register(UserDetail)
  - `list_display = ('name', 'email', 'contact', 'gender', 'dateofbirth')`
  - `search_fields = ('name', 'email', 'contact')`
  - `list_filter = ('gender',)`
- **UserContactAdmin** (admin.ModelAdmin) — admin.register(UserContacts)
  - `list_display = ('name', 'email', 'contact', 'message', 'date')`
  - `search_fields = ('name', 'email')`
  - `list_filter = ('date',)`
- **DoctorsContactAdmin** (admin.ModelAdmin) — admin.register(DoctorsMessage)
  - `list_display = ('name', 'email', 'contact', 'message', 'date')`
  - `search_fields = ('name', 'email')`
  - `list_filter = ('date',)`
- **DoctorDetailAdmin** (admin.ModelAdmin) — admin.register(DoctorDetail)
  - `list_display = ('name', 'email', 'contact', 'experience', 'clinicname', 'city', 'consultationfee')`
  - `search_fields = ('name', 'email', 'city', 'clinicname')`
  - `list_filter = ('city', 'experience')`
- **AppointmentAdmin** (admin.ModelAdmin) — admin.register(bookappointment)
  - `list_display = ('username', 'useremail', 'doctorname', 'doctoremail', 'appdate', 'apptime', 'consultationfee', 'payment')`
  - `search_fields = ('username', 'useremail', 'doctorname', 'doctoremail')`
  - `list_filter = ('appdate', 'payment')`
- **AppointmentHistoryAdmin** (ImportExportModelAdmin) — admin.register(appointmenthistory)
  - `list_display = ('username', 'useremail', 'doctorname', 'doctoremail', 'appdate', 'apptime', 'consultationfee', 'payment')`
  - `search_fields = ('username', 'useremail', 'doctorname', 'doctoremail')`
  - `list_filter = ('appdate', 'payment')`
- **DoctorRatingAdmin** (admin.ModelAdmin) — admin.register(DoctorRating)
  - `list_display = ('doctor', 'patient', 'rating', 'is_verified', 'publication_requested', 'public_approved', 'created_at')`
  - `search_fields = ('doctor__name', 'patient__name')`
  - `list_filter = ('rating', 'is_verified', 'publication_requested', 'public_approved', 'created_at')`
  - `readonly_fields = ('created_at', 'updated_at', 'publication_requested')`
- **MedicalRecordAdmin** (admin.ModelAdmin) — admin.register(MedicalRecord)
  - `list_display = ('patient', 'doctor', 'diagnosis', 'procedure_type', 'follow_up_required', 'created_at')`
  - `search_fields = ('patient__name', 'doctor__name', 'diagnosis')`
  - `list_filter = ('follow_up_required', 'procedure_type', 'created_at')`
  - `readonly_fields = ('created_at', 'updated_at')`
  - `date_hierarchy = 'created_at'`
- **MedicalImageAdmin** (admin.ModelAdmin) — admin.register(MedicalImage)
  - `list_display = ('medical_record', 'image_type', 'uploaded_at')`
  - `search_fields = ('medical_record__patient__name',)`
  - `list_filter = ('image_type', 'uploaded_at')`
  - `readonly_fields = ('uploaded_at',)`
- **PatientAllergyAdmin** (admin.ModelAdmin) — admin.register(PatientAllergy)
  - `list_display = ('patient', 'allergy_name', 'severity', 'added_date')`
  - `search_fields = ('patient__name', 'allergy_name')`
  - `list_filter = ('severity', 'added_date')`
  - `readonly_fields = ('added_date',)`
- **PaymentAdmin** (admin.ModelAdmin) — admin.register(Payment)
  - `actions = ['confirm_cash_payments']`
  - `list_display = ('patient', 'doctor', 'amount', 'payment_method', 'payment_status', 'invoice_number', 'payment_date')`
  - `search_fields = ('patient__name', 'doctor__name', 'invoice_number', 'transaction_id')`
  - `list_filter = ('payment_status', 'payment_method', 'payment_date')`
  - `readonly_fields = ('payment_date', 'invoice_number', 'payment_status', 'verified_at', 'stripe_checkout_session_id', 'stripe_payment_intent_id', 'stripe_charge_id', 'stripe_customer_id', 'transaction_id', 'appointment', 'patient', 'doctor', 'amount', 'payment_method', 'invoice_generated')`
  - Method `has_add_permission`
  - Method `confirm_cash_payments`
  - `date_hierarchy = 'payment_date'`
- **AppointmentFeedbackAdmin** (admin.ModelAdmin) — admin.register(AppointmentFeedback)
  - `list_display = ('patient', 'doctor', 'overall_rating', 'would_recommend', 'created_at')`
  - `search_fields = ('patient__name', 'doctor__name')`
  - `list_filter = ('overall_rating', 'would_recommend', 'created_at')`
  - `readonly_fields = ('created_at',)`
- **NotificationAdmin** (admin.ModelAdmin) — admin.register(Notification)
  - `list_display = ('get_recipient', 'title', 'notification_type', 'is_read', 'created_at')`
  - `search_fields = ('title', 'message')`
  - `list_filter = ('notification_type', 'is_read', 'created_at')`
  - `readonly_fields = ('created_at',)`
  - Method `get_recipient`
  - `get_recipient.short_description = 'Recipient'`
- **RecurringAppointmentAdmin** (admin.ModelAdmin) — admin.register(RecurringAppointment)
  - `list_display = ('patient', 'doctor', 'frequency', 'start_date', 'end_date', 'time', 'is_active')`
  - `search_fields = ('patient__name', 'doctor__name')`
  - `list_filter = ('frequency', 'is_active', 'start_date')`
  - `readonly_fields = ('created_at',)`
- **AppointmentRescheduleAdmin** (admin.ModelAdmin) — admin.register(AppointmentReschedule)
  - `list_display = ('appointment', 'old_date', 'old_time', 'new_date', 'new_time', 'rescheduled_by', 'rescheduled_at')`
  - `search_fields = ('appointment__username', 'appointment__doctorname')`
  - `list_filter = ('rescheduled_by', 'rescheduled_at')`
  - `readonly_fields = ('rescheduled_at',)`
- **AppointmentWaitlistAdmin** (admin.ModelAdmin) — admin.register(AppointmentWaitlist)
  - `list_display = ('patient', 'doctor', 'preferred_date', 'preferred_time', 'is_active', 'notified', 'created_at')`
  - `search_fields = ('patient__name', 'doctor__name')`
  - `list_filter = ('is_active', 'notified', 'preferred_date')`
  - `readonly_fields = ('created_at',)`
- **AppointmentNoShowAdmin** (admin.ModelAdmin) — admin.register(AppointmentNoShow)
  - `list_display = ('patient', 'doctor', 'appointment_date', 'appointment_time', 'marked_at')`
  - `search_fields = ('patient__name', 'doctor__name')`
  - `list_filter = ('appointment_date', 'marked_at')`
  - `readonly_fields = ('marked_at',)`
- **TreatmentPlanAdmin** (admin.ModelAdmin) — admin.register(TreatmentPlan)
  - `list_display = ('title', 'patient', 'doctor', 'total_sessions', 'completed_sessions', 'total_cost', 'paid_amount', 'is_active')`
  - `search_fields = ('title', 'patient__name', 'doctor__name')`
  - `list_filter = ('is_active', 'start_date', 'created_at')`
  - `readonly_fields = ('created_at',)`
  - Method `get_progress`
  - `get_progress.short_description = 'Progress'`
- **TreatmentSessionAdmin** (admin.ModelAdmin) — admin.register(TreatmentSession)
  - `list_display = ('treatment_plan', 'session_number', 'scheduled_date', 'scheduled_time', 'status', 'completed_at')`
  - `search_fields = ('treatment_plan__title', 'treatment_plan__patient__name')`
  - `list_filter = ('status', 'scheduled_date', 'completed_at')`
  - `readonly_fields = ('completed_at',)`
- **TwoFactorAuthAdmin** (admin.ModelAdmin) — admin.register(TwoFactorAuth)
  - `list_display = ('get_recipient', 'is_enabled', 'is_used', 'created_at', 'expires_at')`
  - `search_fields = ('user__email', 'doctor__email')`
  - `list_filter = ('is_enabled', 'is_used', 'created_at')`
  - `readonly_fields = ('created_at', 'expires_at')`
  - Method `get_recipient`
  - `get_recipient.short_description = 'Recipient'`
- **UserRoleAdmin** (admin.ModelAdmin) — admin.register(UserRole)
  - `list_display = ('get_user', 'role', 'is_active', 'assigned_at', 'assigned_by')`
  - `search_fields = ('user__name', 'doctor__name', 'role')`
  - `list_filter = ('role', 'is_active', 'assigned_at')`
  - `readonly_fields = ('assigned_at',)`
  - Method `get_user`
  - `get_user.short_description = 'User'`
- **PermissionAdmin** (admin.ModelAdmin) — admin.register(Permission)
  - `list_display = ('name', 'codename', 'resource', 'action', 'created_at')`
  - `search_fields = ('name', 'codename', 'description')`
  - `list_filter = ('resource', 'action', 'created_at')`
  - `readonly_fields = ('created_at',)`
- **RolePermissionAdmin** (admin.ModelAdmin) — admin.register(RolePermission)
  - `list_display = ('role', 'permission', 'granted_at', 'granted_by')`
  - `search_fields = ('role__role', 'permission__name')`
  - `list_filter = ('granted_at',)`
  - `readonly_fields = ('granted_at',)`
- **AuditLogAdmin** (admin.ModelAdmin) — admin.register(AuditLog)
  - `list_display = ('get_actor', 'action', 'resource_type', 'ip_address', 'timestamp', 'status_code')`
  - `search_fields = ('user__name', 'doctor__name', 'action', 'resource_type', 'ip_address')`
  - `list_filter = ('action', 'resource_type', 'timestamp', 'status_code')`
  - `readonly_fields = ('timestamp',)`
  - `date_hierarchy = 'timestamp'`
  - Method `get_actor`
  - `get_actor.short_description = 'Actor'`
  - Method `has_add_permission`
  - Method `has_change_permission`
- **APIRateLimitAdmin** (admin.ModelAdmin) — admin.register(APIRateLimit)
  - `list_display = ('ip_address', 'endpoint', 'request_count', 'is_blocked', 'last_request')`
  - `search_fields = ('ip_address', 'endpoint')`
  - `list_filter = ('is_blocked', 'last_request')`
  - `readonly_fields = ('window_start', 'last_request')`
- **SearchHistoryAdmin** (admin.ModelAdmin) — admin.register(SearchHistory)
  - `list_display = ('get_user', 'search_query', 'search_type', 'results_count', 'searched_at')`
  - `search_fields = ('user__name', 'doctor__name', 'search_query', 'search_type')`
  - `list_filter = ('search_type', 'searched_at')`
  - `readonly_fields = ('searched_at',)`
  - `date_hierarchy = 'searched_at'`
  - Method `get_user`
  - `get_user.short_description = 'User'`
- **ReportAdmin** (admin.ModelAdmin) — admin.register(Report)
  - `list_display = ('report_type', 'file_format', 'status', 'title', 'generated_at')`
  - `search_fields = ('report_type', 'title')`
  - `list_filter = ('report_type', 'file_format', 'status', 'generated_at')`
  - `readonly_fields = ('generated_at',)`
  - `date_hierarchy = 'generated_at'`
- **ReportScheduleAdmin** (admin.ModelAdmin) — admin.register(ReportSchedule)
  - `list_display = ('report_type', 'frequency', 'is_active', 'last_run', 'next_run')`
  - `search_fields = ('report_type', 'recipients')`
  - `list_filter = ('frequency', 'is_active', 'last_run')`
  - `readonly_fields = ('last_run', 'created_at')`
- **AnalyticsCacheAdmin** (admin.ModelAdmin) — admin.register(AnalyticsCache)
  - `list_display = ('cache_key', 'created_at', 'expires_at')`
  - `search_fields = ('cache_key',)`
  - `list_filter = ('created_at',)`
  - `readonly_fields = ('created_at',)`
  - Method `has_add_permission`

### clinic_ai/admin.py

- **KnowledgeDocumentForm** (forms.ModelForm)
  - Method `clean_file`
- **KnowledgeDocumentAdmin** (admin.ModelAdmin) — admin.register(KnowledgeDocument)
  - `form = KnowledgeDocumentForm`
  - `list_display = ['title', 'approved', 'indexed', 'indexed_at']`
  - `readonly_fields = ['indexed', 'indexed_at', 'uploaded_at']`
  - `actions = ['index_documents']`
  - Method `save_model`
  - Method `index_documents`
- **ReviewedSummaryAdmin** (admin.ModelAdmin) — admin.register(ReviewedSummary)
  - `list_display = ['doctor', 'patient', 'created_at', 'reviewed_at']`
  - `readonly_fields = ['content', 'patient', 'doctor', 'created_at', 'reviewed_at']`

## Verification scope

A successful build validates route modules and type checking. A browser scenario validates the specific action exercised by the automated test; it does not cover every possible interaction on that route. API scenarios use an isolated synthetic PostgreSQL database. Production providers, administrator workflows and actions marked pending require their own functional verification. Legacy pages and endpoints are retained while these checks remain open.

## Executed verification

- Django checks and migration drift check passed. All migrations applied to fresh synthetic PostgreSQL databases.
- Django test suite: **31 passed**, including simultaneous competing booking requests, consent/moderation of public reviews, reopened-slot waitlist notifications, password reset and public enquiries.
- Vitest/React Testing Library: **3 passed**. TypeScript and Vite production build passed.
- Playwright: **2 passed** against freshly seeded synthetic PostgreSQL with real local Django and Vite servers. These covered the patient booking, doctor prescription/history, AI fallback, mobile width/theme and admin report-generation flows.
- Docker Compose configuration validation passed. Docker runtime, Gunicorn startup, remote deployment and live providers remain unverified in this Windows environment.
- Coverage remains partial for the individual actions specifically marked pending in the matrix. The migration acceptance gate remains open.
