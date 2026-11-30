package com.anomalywatch.dto;
import jakarta.validation.constraints.*;
import java.util.Set;
public final class Requests {
 public record Login(@NotBlank @Size(max=80)String username,@NotBlank @Size(max=200)String password){}
 public record Feedback(@NotBlank String sessionId,@Pattern(regexp="CONFIRMED|DISMISSED") @NotNull String decision,@Size(max=2000)String comment,boolean reconsider,@Size(max=2000)String reason,@Pattern(regexp="lstm|transformer|hybrid")String model){}
 public record Model(@NotNull @Pattern(regexp="lstm|transformer|hybrid")String model){}
 public record User(@NotBlank @Size(max=80)String username,@NotBlank @Size(max=120)String displayName,@Size(min=12,max=200)String password,@NotEmpty Set<@Pattern(regexp="ADMIN|ANALYST|ML_ENGINEER")String> roles,Boolean enabled){}
 public record Config(@Min(5) @Max(1440)int inactivityMinutes,@NotBlank String timezone){}
}
