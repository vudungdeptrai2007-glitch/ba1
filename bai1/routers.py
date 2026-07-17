from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from models import Student, Course, Enrollment
from schemas import EnrollmentCreate

router = APIRouter()


@router.post("/enrollments", status_code=status.HTTP_201_CREATED)
def create_enrollment(
    request: EnrollmentCreate,
    db: Session = Depends(get_db)
):

    student = db.query(Student).filter(
        Student.id == request.student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    course = db.query(Course).filter(
        Course.id == request.course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if student.status != "ACTIVE":
        raise HTTPException(
            status_code=400,
            detail="Student is inactive"
        )

    if course.status != "OPEN":
        raise HTTPException(
            status_code=400,
            detail="Course is closed"
        )

    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == request.student_id,
        Enrollment.course_id == request.course_id
    ).first()

    if enrollment:
        raise HTTPException(
            status_code=400,
            detail="Student already enrolled"
        )

    total = db.query(func.count(Enrollment.id)).filter(
        Enrollment.course_id == request.course_id
    ).scalar()

    if total >= course.max_students:
        raise HTTPException(
            status_code=400,
            detail="Course is full"
        )

    new_enrollment = Enrollment(
        student_id=request.student_id,
        course_id=request.course_id
    )

    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)

    return new_enrollment


@router.get("/students/{student_id}/courses")
def get_student_courses(
    student_id: int,
    db: Session = Depends(get_db)
):

    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    courses = (
        db.query(Course)
        .join(Enrollment)
        .filter(
            Enrollment.student_id == student_id
        )
        .all()
    )

    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "courses": [
            {
                "id": c.id,
                "name": c.name
            }
            for c in courses
        ]
    }