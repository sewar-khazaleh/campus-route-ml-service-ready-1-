"""The departments a message can be routed to."""

DEPARTMENTS = {
    "registration": "Admission & Registration Unit (القبول والتسجيل)",
    "finance": "Financial Department (الدائرة المالية)",
    "it_support": "Computer & Information Center (مركز الحاسوب)",
    "student_affairs": "Deanship of Student Affairs (عمادة شؤون الطلبة)",
    "library": "Library (المكتبة)",
    "housing": "Student Housing (الإسكان)",
}

# When the model is not sure, the message goes to a human at the front desk.
FALLBACK_DEPARTMENT = "front_desk"
