package com.anomalywatch.repository;
import com.anomalywatch.entity.BehaviouralSession;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;
import java.util.Optional;
public interface SessionRepository extends JpaRepository<BehaviouralSession,String> {
 @Lock(LockModeType.PESSIMISTIC_WRITE) @Query("select s from BehaviouralSession s where s.id=:id")
 Optional<BehaviouralSession> lockById(@Param("id") String id);
}
